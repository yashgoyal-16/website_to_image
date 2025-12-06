"""
Flask API Server for Product Image Scraper
Provides REST API endpoints to scrape product images from websites
"""
import os
import base64
import tempfile
import shutil
from flask import Flask, request, jsonify
from flask_cors import CORS
from product_image_scraper import ProductImageScraper
from urllib.parse import urlparse

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Configuration
MAX_IMAGES = 20
DEFAULT_IMAGES = 5


def validate_url(url: str) -> bool:
    """Validate if URL is properly formatted"""
    try:
        result = urlparse(url)
        return all([result.scheme in ['http', 'https'], result.netloc])
    except:
        return False


def encode_image_to_base64(image_path: str) -> dict:
    """Encode image file to base64 and return with metadata"""
    try:
        with open(image_path, 'rb') as image_file:
            image_data = image_file.read()
            base64_data = base64.b64encode(image_data).decode('utf-8')
            
            # Determine MIME type from file extension
            ext = os.path.splitext(image_path)[1].lower()
            mime_types = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.webp': 'image/webp',
                '.gif': 'image/gif'
            }
            mime_type = mime_types.get(ext, 'image/jpeg')
            
            return {
                'filename': os.path.basename(image_path),
                'base64': base64_data,
                'mime_type': mime_type,
                'size': len(image_data)
            }
    except Exception as e:
        return None


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Product Image Scraper API',
        'version': '1.0.0'
    }), 200


@app.route('/scrape', methods=['POST', 'GET'])
def scrape_images():
    """
    Scrape product images from a website
    
    POST Request Body (JSON):
    {
        "url": "http://example.com",
        "num_images": 5
    }
    
    GET Query Parameters:
    ?url=http://example.com&num_images=5
    """
    try:
        # Get parameters from request
        if request.method == 'POST':
            data = request.get_json() or {}
            url = data.get('url', '').strip()
            num_images = data.get('num_images', DEFAULT_IMAGES)
        else:  # GET
            url = request.args.get('url', '').strip()
            num_images = request.args.get('num_images', DEFAULT_IMAGES)
        
        # Validate URL
        if not url:
            return jsonify({
                'success': False,
                'error': 'URL parameter is required',
                'message': 'Please provide a valid website URL'
            }), 400
        
        if not validate_url(url):
            return jsonify({
                'success': False,
                'error': 'Invalid URL format',
                'message': 'URL must be a valid HTTP or HTTPS URL'
            }), 400
        
        # Validate num_images
        try:
            num_images = int(num_images)
            if num_images < 1:
                num_images = DEFAULT_IMAGES
            if num_images > MAX_IMAGES:
                num_images = MAX_IMAGES
        except (ValueError, TypeError):
            num_images = DEFAULT_IMAGES
        
        # Create temporary directory for this request
        temp_dir = tempfile.mkdtemp(prefix='scraper_')
        
        try:
            # Initialize scraper
            scraper = ProductImageScraper(
                url=url,
                output_dir=temp_dir,
                num_images=num_images
            )
            
            # Scrape images
            image_paths = scraper.extract()
            
            if not image_paths:
                return jsonify({
                    'success': False,
                    'error': 'No images found',
                    'message': f'No product images found on {url}',
                    'url': url,
                    'num_images': num_images
                }), 404
            
            # Encode images to base64
            encoded_images = []
            for image_path in image_paths:
                encoded = encode_image_to_base64(image_path)
                if encoded:
                    encoded_images.append(encoded)
            
            if not encoded_images:
                return jsonify({
                    'success': False,
                    'error': 'Image encoding failed',
                    'message': 'Failed to encode scraped images',
                    'url': url
                }), 500
            
            # Return success response
            return jsonify({
                'success': True,
                'url': url,
                'num_images': len(encoded_images),
                'requested_images': num_images,
                'images': encoded_images,
                'message': f'Successfully scraped {len(encoded_images)} images from {url}'
            }), 200
            
        finally:
            # Clean up temporary directory
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)
                
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e),
            'url': url if 'url' in locals() else None
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    return jsonify({
        'success': False,
        'error': 'Not found',
        'message': 'The requested endpoint does not exist'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    return jsonify({
        'success': False,
        'error': 'Internal server error',
        'message': 'An unexpected error occurred'
    }), 500


if __name__ == '__main__':
    # Get port from environment variable or use default
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    
    print(f"🚀 Starting Product Image Scraper API on port {port}")
    print(f"📖 API Documentation:")
    print(f"   - Health: GET /health")
    print(f"   - Scrape: POST /scrape or GET /scrape?url=...&num_images=5")
    
    app.run(host='0.0.0.0', port=port, debug=debug)

