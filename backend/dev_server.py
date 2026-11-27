"""Start the local FastAPI and Streamlit servers together."""

import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=8000)
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    if args.api_port == args.port:
        parser.error("The API and Streamlit ports must differ.")
    for port in (args.api_port, args.port):
        if not 1 <= port <= 65535:
            parser.error("Ports must be between 1 and 65535.")
        with socket.socket() as probe:
            try:
                probe.bind((HOST, port))
            except OSError:
                parser.error(f"Local port {port} is already in use or unavailable.")

    env = {**os.environ, "AROGYA_API_PORT": str(args.api_port)}
    api = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", HOST, "--port", str(args.api_port)],
        cwd=ROOT,
    )
    try:
        deadline = time.monotonic() + 20
        while api.poll() is None and time.monotonic() < deadline:
            try:
                with urlopen(f"http://{HOST}:{args.api_port}/api/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except (URLError, TimeoutError):
                time.sleep(0.2)
        else:
            print("The local API did not start.", file=sys.stderr)
            return 1
        return subprocess.call(
            [sys.executable, "-m", "streamlit", "run", "streamlit_app.py", "--server.port", str(args.port)],
            cwd=ROOT, env=env,
        )
    except KeyboardInterrupt:
        return 130
    finally:
        if api.poll() is None:
            api.terminate()
            try:
                api.wait(timeout=5)
            except subprocess.TimeoutExpired:
                api.kill()
                api.wait()


if __name__ == "__main__":
    raise SystemExit(main())
