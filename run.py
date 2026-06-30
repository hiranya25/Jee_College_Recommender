"""Convenience entrypoint: `python run.py` starts the dev server.

For production, prefer running uvicorn/gunicorn directly (see README's
Deployment section) rather than this script, which is intended for local
development with autoreload enabled.
"""
import uvicorn

from app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
