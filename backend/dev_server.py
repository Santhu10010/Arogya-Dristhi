"""Run the FastAPI API and Vite development server together for local demos."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NPM = "npm.cmd" if os.name == "nt" else "npm"


def main() -> int:
    api = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=ROOT,
    )
    try:
        return subprocess.call([NPM, "run", "vite"], cwd=ROOT)
    finally:
        if api.poll() is None:
            api.send_signal(signal.SIGTERM)
            api.wait(timeout=10)


if __name__ == "__main__":
    raise SystemExit(main())
