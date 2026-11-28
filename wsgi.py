"""
Production WSGI Entrypoint for HomeValue AI.
Serves the Flask application via Waitress (Windows/Linux) or Gunicorn (Linux/macOS).
Never runs in debug mode.
"""

import os
import sys
from app import create_app
from config import Config

app = create_app()

if __name__ == "__main__":
    port = Config.PORT
    host = Config.HOST

    print("=" * 65)
    print(" HomeValue AI — Production WSGI Server")
    print(f" Environment : {Config.ENV}")
    print(f" Debug Mode  : False (Production Guard Active)")
    print(f" Endpoint    : http://{host}:{port}")
    print("=" * 65)

    try:
        from waitress import serve
        print("Serving via Waitress production WSGI...")
        serve(app, host=host, port=port, threads=8)
    except ImportError:
        print("Waitress not found, falling back to standard server without debug...")
        app.run(host=host, port=port, debug=False)

