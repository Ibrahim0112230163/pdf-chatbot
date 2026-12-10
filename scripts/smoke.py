"""Start a temporary local server, exercise real HTTP, and stop our own process."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    env = dict(os.environ,ANSWER_MODE="preview")
    process = subprocess.Popen(
        [sys.executable,"-m","uvicorn","app.main:app","--host","127.0.0.1","--port",str(port)],
        cwd=Path(__file__).resolve().parents[1],env=env,
        stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}",timeout=5,trust_env=False) as client:
            for _ in range(40):
                if process.poll() is not None:
                    raise RuntimeError(process.stderr.read().decode(errors="replace"))
                try:
                    health = client.get("/health")
                    health.raise_for_status()
                    break
                except httpx.ConnectError:
                    time.sleep(.1)
            else:
                raise RuntimeError("Server did not become ready")
            assert health.json()["answer_mode"] == "preview"
            assert client.get("/docs").status_code == 200
            response = client.post("/ask",json={"question":"House-price model: 70 m², 5 years old. Price?"})
            response.raise_for_status()
            assert "$179,500.00" in response.json()["answer"]
            assert client.get("/figures/Figure_7.1.1.png").status_code == 200
            print("HTTP smoke test passed: health, API docs, calculation, figure image.")
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        if process.stderr:
            process.stderr.close()


if __name__ == "__main__":
    main()
