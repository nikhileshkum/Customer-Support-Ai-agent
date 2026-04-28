# Roots Chatbot - Setup Guide

## Overview
This is a FastAPI-based chatbot application with environment-based configuration, input validation, and comprehensive logging.

## Setup Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy the example file and configure it:
```bash
cp .env.example .env
```

Edit `.env` with your settings:
```
HOST=0.0.0.0
PORT=8000
DEBUG=False
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
MAX_MESSAGE_LENGTH=1000
MAX_SESSIONS=10000
SESSION_TIMEOUT=3600
OPENROUTER_API_KEY=
OPENROUTER_MODEL=meta-llama/llama-3-8b-instruct
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
LOG_LEVEL=INFO
LOG_FILE=logs/chatbot.log
```

### 3. Run the Application
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Or let FastAPI use your .env settings:
```bash
python -m uvicorn main:app --reload
```

## Free Hosting Recommendation

### Railway
This project is a good fit for Railway because it is a FastAPI app and the chatbot stores data in SQLite.

Recommended Railway setup:
1. Push this repository to GitHub.
2. Create a new Railway project and deploy from the GitHub repo.
3. Generate a public domain from the service Networking settings.
4. Attach a Railway volume and mount it at `/app/data`.
5. Add environment variables from `.env.example`.
6. Set `ALLOWED_ORIGINS` to your Railway domain, for example:
   `ALLOWED_ORIGINS=https://your-app-name.up.railway.app`
7. Set the Railway healthcheck path to `/health`.

Notes:
- Railway injects the `PORT` variable automatically and `main.py` now respects it.
- Mounting the volume at `/app/data` preserves `data/conversations.db` between deployments.
- If you need the OpenRouter-powered features, set `OPENROUTER_API_KEY` in Railway Variables.

## Environment Variables Reference

| Variable | Description | Default |
|----------|-------------|---------|
| `HOST` | Server host address | 0.0.0.0 |
| `PORT` | Server port number | 8000 |
| `DEBUG` | Enable debug mode | False |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins | http://localhost:3000,http://localhost:8000 |
| `MAX_MESSAGE_LENGTH` | Max characters per message | 1000 |
| `MAX_SESSIONS` | Max concurrent sessions | 10000 |
| `SESSION_TIMEOUT` | Session timeout in seconds | 3600 |
| `OPENROUTER_API_KEY` | OpenRouter API key for LLM-backed utilities | |
| `OPENROUTER_MODEL` | OpenRouter model name | meta-llama/llama-3-8b-instruct |
| `OPENROUTER_BASE_URL` | OpenRouter API base URL | https://openrouter.ai/api/v1 |
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | INFO |
| `LOG_FILE` | Path to log file | logs/chatbot.log |

## API Endpoints

### POST /chat
Send a message to the chatbot.

**Request:**
```json
{
  "message": "Track my order",
  "user_id": "user123"
}
```

**Response:**
```json
{
  "response": "📦 Please enter your Order ID to track order.",
  "user_id": "user123",
  "intent": "order_status"
}
```

### GET /
Serve the frontend UI.

## Features

✅ **Environment Configuration** - Use .env files for all settings
✅ **Input Validation** - Pydantic models validate all requests
✅ **Error Handling** - Try-catch blocks with proper HTTP status codes
✅ **Logging** - Rotating file logs + console output
✅ **CORS Protection** - Restricted to allowed origins
✅ **Rate Limiting** - Max sessions enforcement

## Security Improvements

1. **CORS:** Now restricted to specific origins instead of "*"
2. **Validation:** All user inputs validated with Pydantic
3. **Logging:** All operations logged for debugging and auditing
4. **Error Messages:** Generic error responses to prevent info leakage
5. **Session Management:** Max session limit prevents resource exhaustion

## Logging

Logs are stored in `logs/chatbot.log` with automatic rotation when reaching 10MB.

View logs:
```bash
tail -f logs/chatbot.log
```

## Configuration Validation

The application validates all settings on startup and will fail with clear error messages if:
- PORT is invalid (not 1-65535)
- MAX_MESSAGE_LENGTH is <= 0
- SESSION_TIMEOUT is < 60 seconds
- LOG_LEVEL is invalid
- ALLOWED_ORIGINS is empty
