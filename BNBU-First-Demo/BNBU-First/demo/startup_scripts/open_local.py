"""Start the campus app and open its homepage once it is accepting connections."""

import asyncio
import json
import os
import socket
import sqlite3
import sys
from urllib.request import ProxyHandler, build_opener
import webbrowser

import uvicorn

from backend import config, seed_data


HOST = "127.0.0.1"


def open_page(address: str) -> None:
    print(f"BNBU-First: {address}", flush=True)
    if os.getenv("BNBU_OPEN_BROWSER", "1") != "0":
        try:
            webbrowser.open_new_tab(address)
        except (OSError, webbrowser.Error):
            print("Open the address above in your browser.", flush=True)


def is_bnbu_running(port: int) -> bool:
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(f"http://{HOST}:{port}/api/health", timeout=1) as response:
            status = json.load(response)
            return (
                status.get("application") == "bnbu-first-demo"
                and status.get("installation_id") == config.INSTALLATION_ID
            )
    except (OSError, ValueError):
        return False


class BrowserServer(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if self.started:
            await asyncio.to_thread(open_page, f"http://{HOST}:{self.config.port}/")


def main() -> int:
    try:
        preferred = int(os.getenv("BNBU_PORT", "8776"))
        if not 1 <= preferred <= 65535:
            raise ValueError("BNBU_PORT must be between 1 and 65535")
        if is_bnbu_running(preferred):
            open_page(f"http://{HOST}:{preferred}/")
            return 0

        with socket.socket() as listener:
            if sys.platform == "win32":
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                listener.bind((HOST, preferred))
            except OSError:
                listener.bind((HOST, 0))
            port = listener.getsockname()[1]
            seed_data.seed()
            server = BrowserServer(uvicorn.Config("backend.app:app", host=HOST, port=port))
            server.run(sockets=[listener])
            return 0 if server.started else 1
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as error:
        print(f"BNBU-First could not start: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
