"""
start.py — Single command launcher for GraphMind.
Starts Neo4j, FastAPI backend, React frontend, then opens the browser.

Usage:
    python start.py
"""

import subprocess, sys, time, os, threading, webbrowser, socket
from pathlib import Path

ROOT   = Path(__file__).parent
UI_DIR = ROOT / "graphmind-ui"
VENV   = ROOT / ".venv"

PYTHON = str(VENV / "Scripts" / "python.exe") if sys.platform == "win32" else str(VENV / "bin" / "python")
NPM    = "npm.cmd" if sys.platform == "win32" else "npm"

processes = []

def c(msg, color="cyan"):
    codes = {"cyan":"\033[96m","green":"\033[92m","yellow":"\033[93m","red":"\033[91m","reset":"\033[0m"}
    print(f"{codes.get(color,'')}{msg}{codes['reset']}", flush=True)

def stream(proc, prefix, color):
    for line in iter(proc.stdout.readline, b""):
        text = line.decode("utf-8", errors="replace").rstrip()
        if text: c(f"{prefix} {text}", color)

def wait_for_port(port, timeout=60):
    start = time.time()
    while time.time() - start < timeout:
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=1)
            s.close()
            return True
        except (socket.error, ConnectionRefusedError):
            time.sleep(2)
    return False

def start_neo4j():
    c("  [Neo4j]    Checking Neo4j...", "yellow")
    # Check if already running
    if wait_for_port(7687, timeout=3):
        c("  [Neo4j]    ✓ Already running!", "green")
        return
    # Try Windows service
    try:
        subprocess.run(["net", "start", "neo4j"], capture_output=True, timeout=10)
        time.sleep(3)
        if wait_for_port(7687, timeout=5):
            c("  [Neo4j]    ✓ Started via service!", "green")
            return
    except Exception:
        pass
    # Manual fallback
    c("  [Neo4j]    ⚠ Could not auto-start Neo4j.", "red")
    c("  [Neo4j]    Please open Neo4j Desktop and START your GraphMind instance.", "yellow")
    c("  [Neo4j]    Press Enter once it shows RUNNING...", "yellow")
    input()

def start_backend():
    c("  [Backend]  Starting FastAPI...", "cyan")
    proc = subprocess.Popen(
        [PYTHON, "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    processes.append(proc)
    threading.Thread(target=stream, args=(proc, "  [API]  ", "cyan"), daemon=True).start()
    return proc

def start_frontend():
    if not (UI_DIR / "node_modules").exists():
        c("  [Frontend] Installing npm packages...", "yellow")
        subprocess.run([NPM, "install"], cwd=UI_DIR, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    c("  [Frontend] Starting React...", "yellow")
    proc = subprocess.Popen(
        [NPM, "run", "dev"], cwd=UI_DIR,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    processes.append(proc)
    threading.Thread(target=stream, args=(proc, "  [UI]   ", "yellow"), daemon=True).start()
    return proc

def open_browser():
    if wait_for_port(5173, timeout=30):
        time.sleep(1)
        c("  [Browser]  ✓ Opening http://localhost:5173", "green")
        webbrowser.open("http://localhost:5173")
    else:
        c("  [Browser]  Open manually: http://localhost:5173", "yellow")

def main():
    os.system("cls" if sys.platform == "win32" else "clear")
    c("""
  ╔══════════════════════════════════════════════╗
  ║   GraphMind — Self-Evolving Knowledge Graph  ║
  ║   AI Safety & Alignment Research Tool        ║
  ╚══════════════════════════════════════════════╝
    """, "cyan")

    start_neo4j()
    wait_for_port(7687, timeout=60)

    start_backend()
    c("  [Backend]  Waiting for API...", "cyan")
    wait_for_port(8000, timeout=20)
    c("  [Backend]  ✓ Ready!", "green")

    start_frontend()
    threading.Thread(target=open_browser, daemon=True).start()

    c("""
  ╔══════════════════════════════════════════╗
  ║  All services running!                   ║
  ║  Frontend : http://localhost:5173        ║
  ║  Backend  : http://localhost:8000        ║
  ║  API Docs : http://localhost:8000/docs   ║
  ║  Press Ctrl+C to stop everything         ║
  ╚══════════════════════════════════════════╝
    """, "green")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        c("\n\n  Shutting down GraphMind...", "yellow")
    finally:
        for p in processes:
            try: p.terminate()
            except: pass
        c("  Goodbye! 👋\n", "green")

if __name__ == "__main__":
    main()
