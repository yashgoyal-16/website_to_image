# Quick Start Guide - Flask API

## Start the Server

```bash
# Install dependencies (if not already done)
pip install -r requirements.txt

# Start the server
python app.py
```

The server will start on `http://localhost:5000`

## Test the API

### Option 1: Use the test script
```bash
# In another terminal
python test_api.py
```

### Option 2: Use cURL

**Health Check:**
```bash
curl http://localhost:5000/health
```

**Scrape Images (POST):**
```bash
curl -X POST http://localhost:5000/scrape \
  -H "Content-Type: application/json" \
  -d '{"url": "http://baccabucci.com/", "num_images": 5}'
```

**Scrape Images (GET):**
```bash
curl "http://localhost:5000/scrape?url=http://baccabucci.com/&num_images=5"
```

### Option 3: Use Python

```python
import requests
import base64

# Make request
response = requests.post('http://localhost:5000/scrape', json={
    'url': 'http://baccabucci.com/',
    'num_images': 5
})

data = response.json()

if data['success']:
    # Save images
    for img in data['images']:
        image_data = base64.b64decode(img['base64'])
        with open(img['filename'], 'wb') as f:
            f.write(image_data)
        print(f"Saved: {img['filename']}")
```

## Deploy to Production

### Using Gunicorn
```bash
gunicorn -w 4 -b 0.0.0.0:5000 --timeout 120 app:app
```

### Using Railway/Heroku
The `Procfile` is already configured. Just deploy your code!

### Environment Variables
- `PORT`: Server port (default: 5000)
- `FLASK_ENV`: Set to `development` for debug mode

## Response Format

**Success:**
```json
{
  "success": true,
  "url": "http://baccabucci.com/",
  "num_images": 4,
  "requested_images": 5,
  "images": [
    {
      "filename": "product_1.jpg",
      "base64": "base64_encoded_data...",
      "mime_type": "image/jpeg",
      "size": 123456
    }
  ],
  "message": "Successfully scraped 4 images from http://baccabucci.com/"
}
```

**Error:**
```json
{
  "success": false,
  "error": "Error type",
  "message": "Error description"
}
```

