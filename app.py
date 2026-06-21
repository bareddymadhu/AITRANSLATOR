import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "database.db"))
DEFAULT_TRANSLATE_URL = os.getenv("LIBRETRANSLATE_URL", "https://libretranslate.com")
API_KEY = os.getenv("LIBRETRANSLATE_API_KEY", "").strip()
REQUEST_TIMEOUT = int(os.getenv("TRANSLATION_TIMEOUT", "20"))
GOOGLE_TRANSLATE_URL = os.getenv("GOOGLE_TRANSLATE_URL", "https://translate.googleapis.com/translate_a/single")

LANGUAGES = [
    {"code": "auto", "name": "Auto Detect"},
    {"code": "af", "name": "Afrikaans"},
    {"code": "am", "name": "Amharic"},
    {"code": "ar", "name": "Arabic"},
    {"code": "as", "name": "Assamese"},
    {"code": "az", "name": "Azerbaijani"},
    {"code": "ba", "name": "Bashkir"},
    {"code": "be", "name": "Belarusian"},
    {"code": "bg", "name": "Bulgarian"},
    {"code": "bn", "name": "Bengali"},
    {"code": "bo", "name": "Tibetan"},
    {"code": "br", "name": "Breton"},
    {"code": "bs", "name": "Bosnian"},
    {"code": "ca", "name": "Catalan"},
    {"code": "ceb", "name": "Cebuano"},
    {"code": "cs", "name": "Czech"},
    {"code": "cy", "name": "Welsh"},
    {"code": "da", "name": "Danish"},
    {"code": "de", "name": "German"},
    {"code": "dv", "name": "Dhivehi"},
    {"code": "el", "name": "Greek"},
    {"code": "en", "name": "English"},
    {"code": "eo", "name": "Esperanto"},
    {"code": "es", "name": "Spanish"},
    {"code": "et", "name": "Estonian"},
    {"code": "eu", "name": "Basque"},
    {"code": "fa", "name": "Persian"},
    {"code": "fi", "name": "Finnish"},
    {"code": "fil", "name": "Filipino"},
    {"code": "fj", "name": "Fijian"},
    {"code": "fo", "name": "Faroese"},
    {"code": "fr", "name": "French"},
    {"code": "fy", "name": "Frisian"},
    {"code": "ga", "name": "Irish"},
    {"code": "gd", "name": "Scottish Gaelic"},
    {"code": "gl", "name": "Galician"},
    {"code": "gu", "name": "Gujarati"},
    {"code": "ha", "name": "Hausa"},
    {"code": "haw", "name": "Hawaiian"},
    {"code": "he", "name": "Hebrew"},
    {"code": "hi", "name": "Hindi"},
    {"code": "hmn", "name": "Hmong"},
    {"code": "hr", "name": "Croatian"},
    {"code": "ht", "name": "Haitian Creole"},
    {"code": "hu", "name": "Hungarian"},
    {"code": "hy", "name": "Armenian"},
    {"code": "id", "name": "Indonesian"},
    {"code": "ig", "name": "Igbo"},
    {"code": "is", "name": "Icelandic"},
    {"code": "it", "name": "Italian"},
    {"code": "ja", "name": "Japanese"},
    {"code": "jv", "name": "Javanese"},
    {"code": "ka", "name": "Georgian"},
    {"code": "kk", "name": "Kazakh"},
    {"code": "km", "name": "Khmer"},
    {"code": "kn", "name": "Kannada"},
    {"code": "ko", "name": "Korean"},
    {"code": "ku", "name": "Kurdish"},
    {"code": "ky", "name": "Kyrgyz"},
    {"code": "la", "name": "Latin"},
    {"code": "lb", "name": "Luxembourgish"},
    {"code": "lo", "name": "Lao"},
    {"code": "lt", "name": "Lithuanian"},
    {"code": "lv", "name": "Latvian"},
    {"code": "mg", "name": "Malagasy"},
    {"code": "mi", "name": "Maori"},
    {"code": "mk", "name": "Macedonian"},
    {"code": "ml", "name": "Malayalam"},
    {"code": "mn", "name": "Mongolian"},
    {"code": "mr", "name": "Marathi"},
    {"code": "ms", "name": "Malay"},
    {"code": "mt", "name": "Maltese"},
    {"code": "my", "name": "Myanmar (Burmese)"},
    {"code": "ne", "name": "Nepali"},
    {"code": "nl", "name": "Dutch"},
    {"code": "no", "name": "Norwegian"},
    {"code": "ny", "name": "Nyanja"},
    {"code": "or", "name": "Odia"},
    {"code": "pa", "name": "Punjabi"},
    {"code": "pl", "name": "Polish"},
    {"code": "ps", "name": "Pashto"},
    {"code": "pt", "name": "Portuguese"},
    {"code": "qu", "name": "Quechua"},
    {"code": "ro", "name": "Romanian"},
    {"code": "ru", "name": "Russian"},
    {"code": "rw", "name": "Kinyarwanda"},
    {"code": "sa", "name": "Sanskrit"},
    {"code": "sd", "name": "Sindhi"},
    {"code": "si", "name": "Sinhala"},
    {"code": "sk", "name": "Slovak"},
    {"code": "sl", "name": "Slovenian"},
    {"code": "sm", "name": "Samoan"},
    {"code": "sn", "name": "Shona"},
    {"code": "so", "name": "Somali"},
    {"code": "sq", "name": "Albanian"},
    {"code": "sr", "name": "Serbian"},
    {"code": "st", "name": "Sesotho"},
    {"code": "su", "name": "Sundanese"},
    {"code": "sv", "name": "Swedish"},
    {"code": "sw", "name": "Swahili"},
    {"code": "ta", "name": "Tamil"},
    {"code": "te", "name": "Telugu"},
    {"code": "tg", "name": "Tajik"},
    {"code": "th", "name": "Thai"},
    {"code": "tk", "name": "Turkmen"},
    {"code": "tl", "name": "Tagalog"},
    {"code": "tn", "name": "Tswana"},
    {"code": "tr", "name": "Turkish"},
    {"code": "tt", "name": "Tatar"},
    {"code": "ug", "name": "Uyghur"},
    {"code": "uk", "name": "Ukrainian"},
    {"code": "ur", "name": "Urdu"},
    {"code": "uz", "name": "Uzbek"},
    {"code": "vi", "name": "Vietnamese"},
    {"code": "xh", "name": "Xhosa"},
    {"code": "yi", "name": "Yiddish"},
    {"code": "yo", "name": "Yoruba"},
    {"code": "zh", "name": "Chinese"},
    {"code": "zu", "name": "Zulu"},
]

DEFAULT_PREFERENCES = {
    "theme": "light",
    "sourceLanguage": "auto",
    "targetLanguage": "es",
    "autoTranslate": True,
    "voiceRate": 1.0,
}

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


def get_db() -> sqlite3.Connection:
    """Return a SQLite connection with sensible defaults for JSON APIs."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    """Create the tables used by the application if they do not already exist."""

    with get_db() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_language TEXT NOT NULL,
                target_language TEXT NOT NULL,
                source_text TEXT NOT NULL,
                translated_text TEXT NOT NULL,
                detected_source_language TEXT,
                confidence REAL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                history_id INTEGER,
                source_language TEXT NOT NULL,
                target_language TEXT NOT NULL,
                source_text TEXT NOT NULL,
                translated_text TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(source_language, target_language, source_text, translated_text)
            );

            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        existing = connection.execute(
            "SELECT value FROM preferences WHERE key = ?",
            ("ui_preferences",),
        ).fetchone()
        if existing is None:
            connection.execute(
                "INSERT INTO preferences (key, value) VALUES (?, ?)",
                ("ui_preferences", json.dumps(DEFAULT_PREFERENCES)),
            )


def utc_now() -> str:
    """Return the current timestamp in ISO 8601 UTC format."""

    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def language_name(code: str) -> str:
    """Resolve a language code into a display name."""

    for language in LANGUAGES:
        if language["code"] == code:
            return language["name"]
    return code


def load_preferences() -> dict[str, Any]:
    """Load persisted preferences and merge them with defaults."""

    with get_db() as connection:
        row = connection.execute(
            "SELECT value FROM preferences WHERE key = ?",
            ("ui_preferences",),
        ).fetchone()

    if row is None:
        return DEFAULT_PREFERENCES.copy()

    try:
        stored = json.loads(row["value"])
    except json.JSONDecodeError:
        stored = {}

    merged = DEFAULT_PREFERENCES.copy()
    merged.update(stored if isinstance(stored, dict) else {})
    return merged


def save_preferences(preferences: dict[str, Any]) -> None:
    """Persist user interface preferences."""

    merged = DEFAULT_PREFERENCES.copy()
    merged.update(preferences)

    with get_db() as connection:
        connection.execute(
            """
            INSERT INTO preferences (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            ("ui_preferences", json.dumps(merged)),
        )


def parse_response_json(response: requests.Response) -> Any:
    """Extract JSON from a response and raise a clear error if parsing fails."""

    try:
        return response.json()
    except ValueError as exc:
        raise RuntimeError("Translation service returned an invalid response.") from exc


def translate_with_google(text: str, source_language: str, target_language: str) -> dict[str, Any]:
    """Translate text using the public Google Translate endpoint."""

    params = {
        "client": "gtx",
        "sl": source_language,
        "tl": target_language,
        "dt": "t",
        "q": text,
    }

    response = requests.get(GOOGLE_TRANSLATE_URL, params=params, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    data = response.json()

    translated_chunks = []
    for chunk in data[0]:
        if chunk and chunk[0]:
            translated_chunks.append(chunk[0])

    translated_text = "".join(translated_chunks).strip()
    detected_source_language = source_language if source_language != "auto" else str(data[2] or "auto")
    confidence = None
    if source_language == "auto" and len(data) > 6 and isinstance(data[6], (int, float)):
        confidence = float(data[6])
    elif source_language != "auto":
        confidence = 1.0

    if not translated_text:
        raise RuntimeError("The translation service returned an empty translation.")

    return {
        "source_language": source_language,
        "target_language": target_language,
        "detected_source_language": detected_source_language,
        "confidence": confidence,
        "source_language_name": language_name(detected_source_language if source_language == "auto" else source_language),
        "target_language_name": language_name(target_language),
        "translated_text": translated_text,
    }


def detect_language(text: str) -> tuple[str, float | None]:
    """Detect the source language via the configured translation provider."""

    detect_url = f"{DEFAULT_TRANSLATE_URL.rstrip('/')}/detect"
    payload = {"q": text}
    if API_KEY:
        payload["api_key"] = API_KEY

    response = requests.post(detect_url, data=payload, timeout=REQUEST_TIMEOUT)
    if response.status_code >= 400:
        raise RuntimeError("Language detection failed. Verify the translation service URL.")

    data = parse_response_json(response)
    if not isinstance(data, list) or not data:
        return "auto", None

    best = data[0] if isinstance(data[0], dict) else {}
    return str(best.get("language", "auto")), best.get("confidence")


def translate_text(text: str, source_language: str, target_language: str) -> dict[str, Any]:
    """Translate a block of text and return metadata used by the frontend."""

    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Please enter text to translate.")

    try:
        return translate_with_google(clean_text, source_language, target_language)
    except Exception as google_error:
        detected_source_language = source_language
        confidence: float | None = None

        if source_language == "auto":
            detected_source_language, confidence = detect_language(clean_text)

        translate_url = f"{DEFAULT_TRANSLATE_URL.rstrip('/')}/translate"
        payload: dict[str, Any] = {
            "q": clean_text,
            "source": detected_source_language,
            "target": target_language,
            "format": "text",
        }
        if API_KEY:
            payload["api_key"] = API_KEY

        try:
            response = requests.post(translate_url, data=payload, timeout=REQUEST_TIMEOUT)
            if response.status_code >= 400:
                detail = response.text.strip() or "The translation service rejected the request."
                raise RuntimeError(detail)

            data = parse_response_json(response)
            translated_text = str(data.get("translatedText", "")).strip()
            if not translated_text:
                raise RuntimeError("The translation service returned an empty translation.")

            if confidence is None:
                confidence = 1.0 if source_language != "auto" else None

            return {
                "source_language": source_language,
                "target_language": target_language,
                "detected_source_language": detected_source_language,
                "confidence": confidence,
                "source_language_name": language_name(detected_source_language if source_language == "auto" else source_language),
                "target_language_name": language_name(target_language),
                "translated_text": translated_text,
            }
        except Exception as libretranslate_error:
            raise RuntimeError("Translation failed with both Google and LibreTranslate endpoints.") from libretranslate_error


@app.route("/")
def index() -> str:
    return render_template("index.html")


@app.get("/api/languages")
def get_languages():
    return jsonify({"languages": LANGUAGES})


@app.get("/api/preferences")
def get_preferences():
    return jsonify(load_preferences())


@app.post("/api/preferences")
def update_preferences():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify({"error": "Preferences must be sent as a JSON object."}), 400

    save_preferences(payload)
    return jsonify({"message": "Preferences saved successfully.", "preferences": load_preferences()})


@app.get("/api/history")
def get_history():
    limit = min(max(int(request.args.get("limit", 20)), 1), 100)
    with get_db() as connection:
        rows = connection.execute(
            """
            SELECT id, source_language, target_language, source_text, translated_text,
                   detected_source_language, confidence, created_at
            FROM history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return jsonify(
        {
            "history": [
                {
                    "id": row["id"],
                    "source_language": row["source_language"],
                    "target_language": row["target_language"],
                    "source_text": row["source_text"],
                    "translated_text": row["translated_text"],
                    "detected_source_language": row["detected_source_language"],
                    "confidence": row["confidence"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ]
        }
    )


@app.delete("/api/history")
def clear_history():
    with get_db() as connection:
        connection.execute(
            "UPDATE favorites SET history_id = NULL WHERE history_id IS NOT NULL"
        )
        deleted = connection.execute("DELETE FROM history").rowcount

    return jsonify({"message": "History cleared successfully.", "deleted": deleted})


@app.get("/api/favorites")
def get_favorites():
    with get_db() as connection:
        rows = connection.execute(
            """
            SELECT id, history_id, source_language, target_language, source_text, translated_text, created_at
            FROM favorites
            ORDER BY id DESC
            """
        ).fetchall()

    return jsonify(
        {
            "favorites": [
                {
                    "id": row["id"],
                    "history_id": row["history_id"],
                    "source_language": row["source_language"],
                    "target_language": row["target_language"],
                    "source_text": row["source_text"],
                    "translated_text": row["translated_text"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ]
        }
    )


@app.post("/api/favorites")
def add_favorite():
    payload = request.get_json(silent=True) or {}
    required_fields = ["source_language", "target_language", "source_text", "translated_text"]
    if not isinstance(payload, dict) or any(not payload.get(field) for field in required_fields):
        return jsonify({"error": "A complete translation payload is required to save a favorite."}), 400

    history_id = payload.get("history_id")
    with get_db() as connection:
        connection.execute(
            """
            INSERT INTO favorites (history_id, source_language, target_language, source_text, translated_text, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(source_language, target_language, source_text, translated_text)
            DO UPDATE SET history_id = excluded.history_id
            """,
            (
                history_id,
                payload["source_language"],
                payload["target_language"],
                payload["source_text"],
                payload["translated_text"],
                utc_now(),
            ),
        )

    return jsonify({"message": "Favorite saved successfully."})


@app.delete("/api/favorites/<int:favorite_id>")
def delete_favorite(favorite_id: int):
    with get_db() as connection:
        connection.execute("DELETE FROM favorites WHERE id = ?", (favorite_id,))
    return jsonify({"message": "Favorite removed."})


@app.post("/api/translate")
def api_translate():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON payload."}), 400

    text = str(payload.get("text", ""))
    source_language = str(payload.get("source_language", "auto"))
    target_language = str(payload.get("target_language", ""))

    if not target_language:
        return jsonify({"error": "Target language is required."}), 400

    try:
        translation = translate_text(text, source_language, target_language)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except requests.RequestException:
        return jsonify({"error": "Unable to reach the translation service. Check the API URL or network connection."}), 502
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 502

    with get_db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO history (
                source_language,
                target_language,
                source_text,
                translated_text,
                detected_source_language,
                confidence,
                created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                translation["source_language"],
                translation["target_language"],
                text.strip(),
                translation["translated_text"],
                translation["detected_source_language"],
                translation["confidence"],
                utc_now(),
            ),
        )
        history_id = cursor.lastrowid

    translation["history_id"] = history_id
    return jsonify(translation)


@app.get("/health")
def health_check():
    return jsonify({"status": "ok", "database": str(DB_PATH.name)})


init_db()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG", "0") == "1")
