import os
import sys

# Ensure backend root is in Python sys.path so 'app' imports resolve cleanly
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.abspath(os.path.join(current_dir, "..", "backend"))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# pyrefly: ignore[missing-import]
from app.main import app

# Vercel Serverless Function entrypoint export
handler = app

