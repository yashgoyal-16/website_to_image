# Render Deployment Checklist

## Pre-Deployment Checklist

- [ ] Code is pushed to GitHub/GitLab/Bitbucket
- [ ] `requirements.txt` contains all dependencies
- [ ] `Procfile` exists and is correct
- [ ] `app.py` uses `$PORT` environment variable (already done ✓)
- [ ] All imports are available in requirements.txt
- [ ] No hardcoded paths or local file dependencies

## Files Required for Render

- [x] `app.py` - Flask application
- [x] `product_image_scraper.py` - Core scraper
- [x] `requirements.txt` - Dependencies
- [x] `Procfile` - Start command
- [x] `wsgi.py` - WSGI entry point (optional but good to have)

## Render Configuration

### Build Command
```bash
pip install -r requirements.txt
```

### Start Command
```bash
gunicorn -w 4 -b 0.0.0.0:$PORT --timeout 120 app:app
```

### Environment Variables (Optional)
- `FLASK_ENV=production` (optional)

## Quick Deploy Steps

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Ready for Render deployment"
   git push origin main
   ```

2. **Go to Render.com**
   - Sign up/Login
   - Click "New +" → "Web Service"
   - Connect your repository

3. **Configure**
   - Name: `product-image-scraper-api`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn -w 4 -b 0.0.0.0:$PORT --timeout 120 app:app`

4. **Deploy**
   - Click "Create Web Service"
   - Wait for build to complete

5. **Test**
   ```bash
   curl https://your-app.onrender.com/health
   ```

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Build fails | Check requirements.txt has all packages |
| Service crashes | Check logs, verify PORT is used correctly |
| Timeout errors | Increase timeout in gunicorn command |
| Import errors | Ensure all imports are in requirements.txt |

## Post-Deployment

- [ ] Test health endpoint
- [ ] Test scrape endpoint
- [ ] Monitor logs for errors
- [ ] Set up custom domain (optional)

