"""
Shared Jinja2 templates instance for all routes.
"""
from fastapi.templating import Jinja2Templates

# Create shared template instance
templates = Jinja2Templates(directory="app/templates")
