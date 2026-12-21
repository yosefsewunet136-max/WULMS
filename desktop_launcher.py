import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import webview

PROJECT_DIR = Path(__file__).resolve().parent
APP_FILE = PROJECT_DIR / "app.py"
LOG_FILE = PROJECT_DIR / "wulms_desktop.log"


def get_free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def stop_server(process, log_handle):
    if process and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    log_handle.close()


def main():
    if not APP_FILE.exists():
        raise FileNotFoundError("app.py was not found.")

    port = get_free_port()

    log_handle = open(LOG_FILE, "w", encoding="utf-8")

    command = [
        sys.executable,
        "-m", "streamlit",
        "run", str(APP_FILE),
        "--server.address=127.0.0.1",
        f"--server.port={port}",
        "--server.headless=true",
        "--browser.gatherUsageStats=false",
    ]

    process = subprocess.Popen(
        command,
        cwd=str(PROJECT_DIR),
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    url = f"http://127.0.0.1:{port}"

    print("Starting WULMS desktop application...")

    try:
        ready = False

        for _ in range(60):
            if process.poll() is not None:
                break

            try:
                with urllib.request.urlopen(
                    url + "/_stcore/health", timeout=2
                ) as response:
                    if response.status == 200:
                        ready = True
                        break
            except Exception:
                pass

            time.sleep(1)

        if not ready:
            log_handle.flush()
            print("WULMS could not start. Check wulms_desktop.log.")
            print(LOG_FILE.read_text(encoding="utf-8", errors="replace"))
            return

        print("WULMS is ready. Opening desktop window...")

        webview.create_window(
            title="WULMS | Wollo University Laboratory Management System",
            url=url,
            width=1440,
            height=900,
            min_size=(1000, 650),
            resizable=True,
        )

        webview.start()

    finally:
        stop_server(process, log_handle)
        print("WULMS desktop application closed.")


if __name__ == "__main__":
    main()
