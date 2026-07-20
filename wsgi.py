"""Production WSGI entrypoint for Waitress, IIS, Nginx, or another gateway."""
from app import create_app

app = create_app()
