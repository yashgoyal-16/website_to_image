# Product Image Scraper API

A Flask REST API that scrapes product images from e-commerce websites and returns them as base64-encoded data.

## Features

- **REST API**: Simple POST/GET endpoints to scrape product images
- **Smart Product Grouping**: Tries to get multiple images from the same product
- **Base64 Encoding**: Returns images as base64-encoded data in JSON
- **Error Handling**: Comprehensive error handling with clear messages
- **CORS Support**: Cross-origin requests enabled

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### Start the Server

```bash
# Development
python app.py

# Production (using gunicorn)
gunicorn -w 4 -b 0.0.0.0:5000 --timeout 120 app:app
```

The server will start on `http://localhost:5000` by default.

## API Endpoints

### Health Check
```bash
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "Product Image Scraper API",
  "version": "1.0.0"
}
```

### Scrape Product Images (POST)
```bash
POST /scrape
Content-Type: application/json

{
  "url": "http://baccabucci.com/",
  "num_images": 5
}
```

### Scrape Product Images (GET)
```bash
GET /scrape?url=http://baccabucci.com/&num_images=5
```

**Success Response:**
```json
{
  "success": true,
  "url": "http://baccabucci.com/",
  "num_images": 4,
  "requested_images": 5,
  "images": [
    {
      "filename": "product_1.jpg",
      "base64": "base64_encoded_image_data...",
      "mime_type": "image/jpeg",
      "size": 123456
    }
  ],
  "message": "Successfully scraped 4 images from http://baccabucci.com/"
}
```

**Error Response:**
```json
{
  "success": false,
  "error": "Error type",
  "message": "Error description"
}
```

## Usage Examples

### cURL
```bash
# POST request
curl -X POST http://localhost:5000/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "http://baccabucci.com/", "num_images": 5}'

# GET request
curl "http://localhost:5000/scrape?url=http://baccabucci.com/&num_images=5"
```

### Python
```python
import requests
import base64

response = requests.post('http://localhost:5000/scrape', json={
    'url': 'http://baccabucci.com/',
    'num_images': 5
})

data = response.json()
if data['success']:
    for img in data['images']:
        image_data = base64.b64decode(img['base64'])
        with open(img['filename'], 'wb') as f:
            f.write(image_data)
```

### JavaScript
```javascript
fetch('http://localhost:5000/scrape', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    url: 'http://baccabucci.com/',
    num_images: 5
  })
})
.then(response => response.json())
.then(data => {
  if (data.success) {
    data.images.forEach(img => {
      const imageData = atob(img.base64);
      // Use imageData as needed
    });
  }
});
```

## Deployment

### Local Development
```bash
python app.py
```

### Production with Gunicorn
```bash
gunicorn -w 4 -b 0.0.0.0:5000 --timeout 120 app:app
```

### Cloud Platforms (Heroku, Railway, Render)
The `Procfile` is already configured. Just deploy your code!

### Environment Variables
- `PORT`: Server port (default: 5000)
- `FLASK_ENV`: Set to `development` for debug mode

## Project Structure

```
website_to_product/
├── app.py                      # Flask API server
├── wsgi.py                     # WSGI entry point
├── product_image_scraper.py    # Core scraper module
├── requirements.txt            # Python dependencies
├── Procfile                    # Deployment configuration
├── README.md                   # This file
└── QUICKSTART.md               # Quick start guide
```

## Notes

- Images are returned as base64-encoded data in JSON
- GIF files are never downloaded
- The scraper filters out logos, banners, and other non-product images
- Smart product grouping: tries to get images from same product, falls back to different products if needed
- Maximum 20 images per request (configurable)
