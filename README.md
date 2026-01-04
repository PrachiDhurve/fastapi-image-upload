# FastAPI Image Upload Backend

A FastAPI backend that supports image/video uploads using ImageKit,
async SQLAlchemy, and Swagger UI.

## Features
- Upload images/videos
- Store metadata in DB
- Serve feed API
- ImageKit integration

## Tech Stack
- FastAPI
- SQLAlchemy (Async)
- ImageKit
- SQLite

## Setup
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.app:app --reload
