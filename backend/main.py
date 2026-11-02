import os
import sys

# Ensure backend root is in Python sys.path so 'app' imports resolve cleanly
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from app.main import app

# Export as 'app' for ASGI servers / Vercel Services entrypoint
# e.g. "backend/main.py:app" or "main:app"

