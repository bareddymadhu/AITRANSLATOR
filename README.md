# Transluxe - Smart Translator

A modern, responsive translation web app built with Flask, HTML, CSS, JavaScript, and SQLite. The app is designed to feel similar to Google Translate while staying compact enough to run locally.

## Features

- 100+ language options with searchable dropdowns
- Auto-detect source language
- Real-time translation with debounce
- Dark and light themes
- Swap, clear, copy, download, and favorite actions
- Speech-to-text voice input
- Text-to-speech output for both panels
- Translation history and favorites stored in SQLite
- Character counter and word counter
- Toast notifications and loading animation
- Mobile responsive glassmorphism UI
- Keyboard shortcuts

## Backend

The app uses the LibreTranslate API by default. You can point it at any compatible LibreTranslate instance by setting environment variables.

### Environment variables

- `LIBRETRANSLATE_URL` - Base URL for the translation service. Default: `https://libretranslate.com`
- `LIBRETRANSLATE_API_KEY` - API key if your provider requires one
- `TRANSLATION_TIMEOUT` - Request timeout in seconds. Default: `20`
- `PORT` - Flask port. Default: `5000`
- `FLASK_DEBUG` - Set to `1` for development mode

## Project Structure

- `app.py`
- `templates/index.html`
- `static/css/style.css`
- `static/js/script.js`
- `database.db`
- `requirements.txt`
- `README.md`

## Installation

1. Create and activate a virtual environment.
2. Install dependencies.
3. Run the Flask app.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:FLASK_DEBUG = "1"
python app.py
```

### Open the app

Visit `http://localhost:5000` in your browser.

## Render Deployment

This app is ready to deploy on Render.

### Build settings

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`

### Environment variables

- `DATABASE_PATH` - Optional SQLite path. Set this to a mounted disk path on Render if you want history and favorites to persist.
- `LIBRETRANSLATE_URL` - Base URL for the translation service.
- `LIBRETRANSLATE_API_KEY` - API key if your provider requires one.
- `TRANSLATION_TIMEOUT` - Request timeout in seconds.
- `PORT` - Render provides this automatically.

### Notes for SQLite persistence

If you want translation history and favorites to survive deploys, add a persistent disk on Render and point `DATABASE_PATH` to that mounted location, such as `/var/data/database.db`.

## Database Setup

The SQLite database is created automatically on first run as `database.db`. The application initializes these tables:

- `history` - translation history
- `favorites` - saved favorite translations
- `preferences` - user settings such as theme and default languages

If you want to reset the database, stop the app and delete `database.db`. The schema will be recreated the next time you launch the server.

## API Endpoints

- `GET /api/languages` - list available languages
- `GET /api/preferences` - load saved preferences
- `POST /api/preferences` - update preferences
- `GET /api/history` - fetch recent translations
- `GET /api/favorites` - fetch favorites
- `POST /api/favorites` - save a favorite translation
- `DELETE /api/favorites/<id>` - remove a favorite
- `POST /api/translate` - translate text
- `GET /health` - health check

## Keyboard Shortcuts

- `Ctrl + Enter` - Translate now
- `Ctrl + Shift + C` - Copy translation
- `Ctrl + L` - Clear text

## Notes

- Browser speech features depend on support from the current browser.
- If the translation service is unavailable, verify your LibreTranslate URL and network access.
