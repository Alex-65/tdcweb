"""
WSGI entry point for The Dreamer's Cave backend.
Used by Gunicorn in production.

Usage:
    gunicorn -w 4 -b 127.0.0.1:$FLASK_PORT wsgi:app

Development:
    flask run
    or
    python wsgi.py   (binds 127.0.0.1; the debugger is on only with FLASK_DEBUG=1)
"""
import os
from app import create_app
from app.config import Config

app = create_app()

if __name__ == '__main__':
    # Development server: loopback only. The Werkzeug debugger executes
    # arbitrary code for whoever reaches it, so it is opt-in.
    port = int(os.environ.get('FLASK_PORT', Config.FLASK_PORT))
    debug = os.environ.get('FLASK_DEBUG') == '1'
    app.run(host='127.0.0.1', port=port, debug=debug)
