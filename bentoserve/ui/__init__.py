"""Web UI, mounted on the BentoML service at /ui.

Plain HTML, CSS and JavaScript in ./static, no build step and no CDN, so it
works offline next to a local Ollama.
"""

from pathlib import Path

from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = Starlette(routes=[Mount("/", StaticFiles(directory=STATIC_DIR, html=True))])
