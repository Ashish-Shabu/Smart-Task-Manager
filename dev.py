"""
dev.py — Start Flask backend and Vite frontend in a single terminal.

Run from the project root:
    python dev.py

Press Ctrl+C to stop both servers.
"""

import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"


def stream(proc, prefix, color):
    """Read lines from a process stream and print them with a colored prefix."""
    reset = "\033[0m"
    for line in proc.stdout:
        print(f"{color}[{prefix}]{reset} {line}", end="")


def main():
    cyan  = "\033[36m"
    green = "\033[32m"

    print(f"\n{green}Starting Smart Task Manager...{chr(27)}[0m")
    print(f"  Backend  → http://localhost:5000")
    print(f"  Frontend → http://localhost:5173")
    print("  Press Ctrl+C to stop.\n")

    backend = subprocess.Popen(
        [sys.executable, "run.py"],
        cwd=BACKEND_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    frontend = subprocess.Popen(
        [npm, "run", "dev"],
        cwd=FRONTEND_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    # Each process gets a daemon thread printing its output.
    threading.Thread(target=stream, args=(backend,  "flask", cyan),  daemon=True).start()
    threading.Thread(target=stream, args=(frontend, "vite",  green), daemon=True).start()

    try:
        backend.wait()
        frontend.wait()
    except KeyboardInterrupt:
        print("\n\033[33mShutting down...\033[0m")
        backend.terminate()
        frontend.terminate()
        backend.wait()
        frontend.wait()
        print("Stopped.")


if __name__ == "__main__":
    main()
