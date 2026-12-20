"""Portable production entry point; works on both Windows and Linux."""
import os

from waitress import serve
from web import app

if __name__ == "__main__":
    serve(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")),
          threads=4, max_request_body_size=21 * 1024 * 1024,
          channel_timeout=120, ident="PDF2Word")
