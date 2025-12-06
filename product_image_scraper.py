"""
Product Image Scraper Module
Extracts product images from e-commerce websites for use with ModelShootGenerator
"""
import requests
from bs4 import BeautifulSoup
import os
from urllib.parse import urljoin, urlparse
from PIL import Image
import io
from typing import List, Dict, Optional, Tuple
import re
from collections import Counter


class ProductImageScraper:
    def __init__(self, url: str, output_dir: str = "product_images", num_images: int = 5):
        """
        Initialize the ProductImageScraper
        
        Args:
            url: Website URL to scrape product images from
            output_dir: Directory to save downloaded images (default: "product_images")
            num_images: Number of product images to extract (default: 5)
        """
        self.url = url
        self.output_dir = output_dir
        self.num_images = num_images
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
    def fetch_page(self) -> Optional[str]:
        """Fetch the HTML content of the website"""
        try:
            response = self.session.get(self.url, timeout=10)
            response.raise_for_status()
            return response.text
        except Exception as e:
            print(f"❌ Error fetching page: {e}")
            return None
    
    def find_product_images(self, html: str) -> List[Dict]:
        """Find product images from the HTML"""
        soup = BeautifulSoup(html, 'lxml')
        images = []
        
        # Find all img tags
        img_tags = soup.find_all('img')
        
        for img in img_tags:
            # Get image source (handle lazy loading)
            src = (img.get('src') or 
                   img.get('data-src') or 
                   img.get('data-lazy-src') or 
                   img.get('data-original') or
                   img.get('data-image') or
                   img.get('data-srcset'))
            
            if not src:
                continue
            
            # Skip data: URLs (inline images, SVGs)
            if src.startswith('data:'):
                continue
            
            # Skip GIF files
            if src.lower().endswith('.gif') or '.gif?' in src.lower():
                continue
            
            # Handle srcset (take first URL if multiple)
            if ',' in src:
                src = src.split(',')[0].strip().split()[0]
            
            # Convert relative URLs to absolute
            full_url = urljoin(self.url, src)
            
            # Skip GIF files (double check after URL join)
            if full_url.lower().endswith('.gif') or '.gif?' in full_url.lower():
                continue
            
            # Filter out common non-product images
            if self.is_product_image(img, full_url):
                images.append({
                    'url': full_url,
                    'alt': img.get('alt', ''),
                    'title': img.get('title', ''),
                    'element': img
                })
        
        # Remove duplicates based on URL
        seen_urls = set()
        unique_images = []
        for img in images:
            # Normalize URL for comparison (remove query params that might differ)
            normalized_url = urlparse(img['url'])._replace(query='').geturl()
            if normalized_url not in seen_urls:
                seen_urls.add(normalized_url)
                unique_images.append(img)
        
        return unique_images
    
    def find_product_containers(self, soup: BeautifulSoup) -> List:
        """Find product containers in the HTML"""
        product_containers = []
        
        # Common product container patterns
        container_selectors = [
            {'class': re.compile(r'product', re.I)},
            {'class': re.compile(r'item', re.I)},
            {'class': re.compile(r'card', re.I)},
            {'class': re.compile(r'grid-item', re.I)},
            {'class': re.compile(r'collection-item', re.I)},
            {'id': re.compile(r'product', re.I)},
        ]
        
        # Try to find product containers
        for selector in container_selectors:
            containers = soup.find_all(['div', 'article', 'section', 'li'], selector)
            for container in containers:
                # Check if container has product-related classes/ids
                container_class = ' '.join(container.get('class', [])).lower()
                container_id = (container.get('id') or '').lower()
                
                # Skip if it's a navigation or UI element
                if any(ui_kw in container_class or ui_kw in container_id 
                       for ui_kw in ['nav', 'menu', 'sidebar', 'widget', 'toolbar', 'header', 'footer']):
                    continue
                
                # Check if it contains product-related keywords
                if any(kw in container_class or kw in container_id 
                       for kw in ['product', 'item', 'card', 'collection']):
                    if container not in product_containers:
                        product_containers.append(container)
        
        return product_containers
    
    def extract_product_id_from_url(self, url: str) -> Optional[str]:
        """Extract product identifier from URL pattern"""
        try:
            parsed = urlparse(url)
            path = parsed.path.lower()
            
            # Common patterns: /products/123/image.jpg, /item/456/photo.jpg
            patterns = [
                r'/products?/([^/]+)',
                r'/item[s]?/([^/]+)',
                r'/catalog/([^/]+)',
                r'/product-([^/]+)',
                r'product[_-]?(\d+)',
                r'item[_-]?(\d+)',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, path)
                if match:
                    return match.group(1)
            
            # Try to extract from filename if it contains product ID
            filename = os.path.basename(path)
            # Look for UUIDs or product IDs in filename
            uuid_pattern = r'([a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})'
            match = re.search(uuid_pattern, filename, re.I)
            if match:
                return match.group(1)
            
            # Extract numeric ID from filename
            num_match = re.search(r'(\d+)', filename)
            if num_match:
                return num_match.group(1)
                
        except:
            pass
        
        return None
    
    def group_images_by_product(self, images: List[Dict], soup: BeautifulSoup) -> List[List[Dict]]:
        """
        Group images by product using container and URL patterns
        
        Returns:
            List of product groups, each containing images from the same product
        """
        if not images:
            return []
        
        # Method 1: Group by container
        product_containers = self.find_product_containers(soup)
        container_groups = {}
        
        for img_info in images:
            img_element = img_info['element']
            # Find which container this image belongs to by traversing up the tree
            parent = img_element.parent
            depth = 0
            max_depth = 10
            found_container = False
            
            while parent and parent.name != 'body' and depth < max_depth and not found_container:
                # Check if this parent is a product container
                for i, container in enumerate(product_containers):
                    if parent == container:
                        if i not in container_groups:
                            container_groups[i] = []
                        if img_info not in container_groups[i]:
                            container_groups[i].append(img_info)
                        found_container = True
                        break
                
                parent = parent.parent
                depth += 1
        
        # Method 2: Group by URL pattern (product ID)
        url_groups = {}
        for img_info in images:
            product_id = self.extract_product_id_from_url(img_info['url'])
            if product_id:
                if product_id not in url_groups:
                    url_groups[product_id] = []
                url_groups[product_id].append(img_info)
        
        # Combine both methods - prefer URL grouping (more accurate), supplement with container grouping
        final_groups = []
        used_images = set()
        
        # First, use URL groups (more reliable for same product)
        for product_id, group in url_groups.items():
            if len(group) >= 2:  # Only consider groups with 2+ images
                # Filter out images that look like UI elements or non-product images
                filtered_group = []
                ui_keywords = ['delivery', 'return', 'exchange', 'matching', 'barcode', 'app', 
                              'warranty', 'customer', 'policy', 'service', 'support', 'collection',
                              'gif', 'icon', 'logo', 'banner']
                for img in group:
                    url_lower = img['url'].lower()
                    alt_lower = (img.get('alt', '') or '').lower()
                    filename = os.path.basename(urlparse(img['url']).path).lower()
                    # Skip if it's clearly not a product image
                    if not any(skip in url_lower or skip in alt_lower or skip in filename 
                              for skip in ui_keywords):
                        # Also check file extension - prefer jpg, png, webp over gif
                        if not filename.endswith('.gif'):
                            filtered_group.append(img)
                
                if len(filtered_group) >= 2:
                    final_groups.append(filtered_group)
                    for img in filtered_group:
                        used_images.add(id(img))
        
        # Then, add container groups that weren't already included (and have URL similarity)
        for container_id, group in container_groups.items():
            if len(group) >= 2:
                # Check if images in this group have similar URLs (same product)
                url_similarity = self._check_url_similarity(group)
                if url_similarity:
                    # Filter out UI elements
                    ui_keywords = ['delivery', 'return', 'exchange', 'matching', 'barcode', 'app',
                                  'warranty', 'customer', 'policy', 'service', 'support', 'collection',
                                  'gif', 'icon', 'logo', 'banner']
                    filtered_group = []
                    for img in group:
                        if id(img) not in used_images:
                            url_lower = img['url'].lower()
                            filename = os.path.basename(urlparse(img['url']).path).lower()
                            if not any(skip in url_lower or skip in filename for skip in ui_keywords):
                                if not filename.endswith('.gif'):
                                    filtered_group.append(img)
                    if len(filtered_group) >= 2:
                        final_groups.append(filtered_group)
                        for img in filtered_group:
                            used_images.add(id(img))
        
        # If no groups found, try to group by similar URL paths
        if not final_groups:
            path_groups = {}
            for img_info in images:
                parsed = urlparse(img_info['url'])
                # Get directory path (parent of filename)
                path_parts = parsed.path.split('/')
                if len(path_parts) >= 2:
                    # Use parent directory as grouping key
                    parent_dir = '/'.join(path_parts[:-1])
                    if parent_dir not in path_groups:
                        path_groups[parent_dir] = []
                    path_groups[parent_dir].append(img_info)
            
            # Add groups with 2+ images
            for path, group in path_groups.items():
                if len(group) >= 2:
                    final_groups.append(group)
        
        return final_groups
    
    def _check_url_similarity(self, images: List[Dict]) -> bool:
        """Check if images have similar URL patterns (likely same product)"""
        if len(images) < 2:
            return False
        
        # Extract base paths from URLs
        base_paths = []
        for img in images:
            parsed = urlparse(img['url'])
            path_parts = parsed.path.split('/')
            # Get meaningful path parts (skip empty strings)
            meaningful_parts = [p for p in path_parts if p and p not in ['', 'images', 'img', 'media']]
            if len(meaningful_parts) >= 2:
                # Use first 2-3 parts as base
                base = '/'.join(meaningful_parts[:2])
                base_paths.append(base.lower())
        
        if not base_paths:
            return False
        
        # Check if at least 2 images share the same base path
        path_counts = Counter(base_paths)
        # If most images share the same base path, they're likely the same product
        most_common_count = path_counts.most_common(1)[0][1] if path_counts else 0
        return most_common_count >= 2
    
    def is_product_image(self, img_element, url: str) -> bool:
        """Determine if an image is likely a product image"""
        # Skip common non-product images
        skip_keywords = [
            'logo', 'icon', 'banner', 'header', 'footer', 
            'social', 'facebook', 'twitter', 'instagram', 'youtube',
            'cart', 'menu', 'button', 'arrow', 'close', 'hamburger',
            'loading', 'placeholder', 'avatar', 'profile',
            'badge', 'star', 'rating', 'checkout', 'payment',
            'advertisement', 'ad', 'sponsor', 'newsletter', 'subscribe',
            'barcode', 'qr', 'app', 'download', 'playstore', 'appstore',
            'widget', 'decoration', 'pattern', 'background', 'texture',
            'slider', 'carousel', 'hero', 'cover', 'overlay',
            'delivery', 'return', 'exchange', 'warranty', 'customer',
            'matching', 'collection', 'policy', 'service', 'support'
        ]
        
        # Check alt text, title, class, and URL
        alt_text = (img_element.get('alt') or '').lower()
        title_text = (img_element.get('title') or '').lower()
        class_text = ' '.join(img_element.get('class', [])).lower()
        id_text = (img_element.get('id') or '').lower()
        url_lower = url.lower()
        
        # Skip if contains skip keywords
        for keyword in skip_keywords:
            if (keyword in alt_text or keyword in title_text or 
                keyword in class_text or keyword in id_text or keyword in url_lower):
                return False
        
        # Check for product-related keywords
        product_keywords = [
            'product', 'shoe', 'sneaker', 'boot', 'item',
            'collection', 'variant', 'color', 'size', 'style',
            'catalog', 'gallery', 'thumbnail', 'main', 'featured'
        ]
        
        # Check if image is in a product container (more strict checking)
        parent = img_element.parent
        depth = 0
        max_depth = 6
        found_product_container = False
        while parent and parent.name != 'body' and depth < max_depth:
            parent_class = ' '.join(parent.get('class', [])).lower()
            parent_id = (parent.get('id') or '').lower()
            parent_tag = parent.name.lower()
            
            # Check for product-related containers (must have strong indicators)
            if any(keyword in parent_class or keyword in parent_id for keyword in product_keywords):
                # Additional check: make sure it's not a navigation or UI element
                if not any(ui_kw in parent_class for ui_kw in ['nav', 'menu', 'sidebar', 'widget', 'toolbar']):
                    found_product_container = True
                    break
            
            # Check for common product container tags with product-related classes
            if parent_tag in ['article', 'section', 'div', 'a']:
                if any(kw in parent_class for kw in ['product', 'item', 'card', 'grid-item', 'collection-item']):
                    # Make sure it's not a UI element
                    if not any(ui_kw in parent_class for ui_kw in ['nav', 'menu', 'sidebar', 'widget']):
                        found_product_container = True
                        break
                
            parent = parent.parent
            depth += 1
        
        if found_product_container:
            return True
        
        # Check URL patterns (common product image patterns) - but be more selective
        url_indicators = ['product', 'item', 'catalog']
        url_path = urlparse(url).path.lower()
        
        # Check for product-specific URL patterns
        if any(indicator in url_path for indicator in url_indicators):
            # Skip if it's clearly not a product (like /products/logo.png)
            if not any(skip in url_lower for skip in ['logo', 'icon', 'banner', 'app']):
                return True
        
        # Check for Shopify/Common e-commerce CDN patterns
        if '/products/' in url_path or '/catalog/' in url_path:
            # Make sure filename looks like a product image (not a UI element)
            filename = os.path.basename(url_path).lower()
            if not any(skip in filename for skip in ['logo', 'icon', 'banner', 'badge', 'app']):
                return True
        
        # Check if alt/title contains product info
        if any(keyword in alt_text or keyword in title_text for keyword in product_keywords):
            return True
        
        # Check image dimensions if available
        width = img_element.get('width')
        height = img_element.get('height')
        if width and height:
            try:
                w, h = int(width), int(height)
                # Product images are usually larger (at least 200x200)
                if w >= 200 and h >= 200:
                    return True
            except:
                pass
        
        # Final check: if we have a reasonable alt text with product keywords, it's likely a product
        if alt_text and len(alt_text) > 5:  # Meaningful alt text
            if any(keyword in alt_text for keyword in ['shoe', 'sneaker', 'boot', 'product', 'item']):
                # But skip if it's clearly a UI element
                if not any(skip in alt_text for skip in ['logo', 'icon', 'button', 'menu']):
                    return True
        
        return False
    
    def download_image(self, image_url: str, filename: str) -> bool:
        """Download and save an image"""
        try:
            # Final check: Never download GIF files
            if image_url.lower().endswith('.gif') or '.gif?' in image_url.lower():
                return False
            
            response = self.session.get(image_url, timeout=15, stream=True)
            response.raise_for_status()
            
            # Check if it's actually an image
            content_type = response.headers.get('content-type', '')
            if 'image' not in content_type:
                return False
            
            # Skip GIF content type
            if 'gif' in content_type.lower():
                return False
            
            # Read image data
            image_data = response.content
            
            # Verify it's a valid image
            try:
                img = Image.open(io.BytesIO(image_data))
                img.verify()
                
                # Check minimum size (product images should be reasonably sized)
                img.seek(0)  # Reset after verify
                width, height = img.size
                if width < 100 or height < 100:
                    return False
                    
            except Exception as e:
                return False
            
            # Save the image
            filepath = os.path.join(self.output_dir, filename)
            with open(filepath, 'wb') as f:
                f.write(image_data)
            
            return True
        except Exception as e:
            print(f"⚠️  Error downloading {image_url}: {e}")
            return False
    
    def extract(self) -> List[str]:
        """
        Main extraction method with smart product grouping and fallback
        
        Returns:
            List of file paths to downloaded product images
        """
        print(f"🔍 Fetching website: {self.url}")
        html = self.fetch_page()
        
        if not html:
            print("❌ Failed to fetch the website")
            return []
        
        print("🔎 Finding product images...")
        soup = BeautifulSoup(html, 'lxml')
        images = self.find_product_images(html)
        
        if not images:
            print("❌ No product images found")
            return []
        
        print(f"✅ Found {len(images)} potential product images")
        
        # Try to group images by product
        print("🔗 Attempting to group images by product...")
        product_groups = self.group_images_by_product(images, soup)
        
        selected_images = []
        use_grouping = False
        
        # Primary strategy: Try to get images from same product
        if product_groups:
            # Select the first product group with most images
            first_group = max(product_groups, key=len)
            num_needed = min(self.num_images, len(first_group))
            
            if num_needed >= 3:  # Only use grouping if we can get at least 3 images
                print(f"✅ Found product group with {len(first_group)} images")
                selected_images = first_group[:num_needed]
                use_grouping = True
            elif len(first_group) >= 2:
                # Try to combine with other groups from same product
                # Check if we can get more from URL pattern matching
                product_id = self.extract_product_id_from_url(first_group[0]['url'])
                if product_id:
                    # Find more images with same product ID
                    additional_images = [img for img in images 
                                        if self.extract_product_id_from_url(img['url']) == product_id
                                        and img not in first_group]
                    combined = first_group + additional_images[:self.num_images - len(first_group)]
                    if len(combined) >= 3:
                        selected_images = combined[:self.num_images]
                        use_grouping = True
                        print(f"✅ Combined images from same product: {len(selected_images)} images")
        
        # Fallback strategy: Use original method (different products)
        if not use_grouping or len(selected_images) < 3:
            if use_grouping:
                print("⚠️  Not enough images from same product, falling back to different products...")
            else:
                print("ℹ️  Using different product images (grouping not available)")
            selected_images = images[:self.num_images]
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Download images
        downloaded_paths = []
        for i, img_info in enumerate(selected_images, 1):
            url = img_info['url']
            # Generate filename
            parsed_url = urlparse(url)
            filename = os.path.basename(parsed_url.path)
            
            # If no filename or no extension, create one
            if not filename or '.' not in filename:
                # Try to get extension from URL or content type
                ext = '.jpg'  # default
                filename = f"product_{i}{ext}"
            else:
                # Ensure unique filename
                base, ext = os.path.splitext(filename)
                if not ext:
                    ext = '.jpg'
                counter = 1
                while os.path.exists(os.path.join(self.output_dir, filename)):
                    filename = f"{base}_{counter}{ext}"
                    counter += 1
            
            print(f"📥 Downloading image {i}/{len(selected_images)}: {filename}")
            if self.download_image(url, filename):
                filepath = os.path.join(self.output_dir, filename)
                downloaded_paths.append(filepath)
        
        if use_grouping and len(downloaded_paths) >= 3:
            print(f"\n✅ Successfully downloaded {len(downloaded_paths)} images from same product to '{self.output_dir}' directory")
        else:
            print(f"\n✅ Successfully downloaded {len(downloaded_paths)} images to '{self.output_dir}' directory")
        
        return downloaded_paths


def main():
    """Example usage"""
    import sys
    
    # Get URL from command line or use default
    if len(sys.argv) > 1:
        url = sys.argv[1]
    else:
        url = input("Enter website URL: ").strip()
    
    # Get number of images (optional)
    num_images = 5
    if len(sys.argv) > 2:
        try:
            num_images = int(sys.argv[2])
        except:
            pass
    
    # Extract images
    scraper = ProductImageScraper(url, num_images=num_images)
    image_paths = scraper.extract()
    
    # Print results
    if image_paths:
        print("\n📸 Downloaded images:")
        for path in image_paths:
            print(f"  - {path}")


if __name__ == "__main__":
    main()

