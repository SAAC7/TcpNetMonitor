import argparse
import json
import socket
import threading
import time
from datetime import datetime, timezone
from pathlib import Path


class DiagnosticServer:
    # Initializes the TCP diagnostic server state, thread lock, and log file.
    def __init__(self, host: str, port: int, inventory_path: Path, log_path: Path) -> None:
        self.host = host
        self.port = port
        self.inventory_path = inventory_path
        self.log_path = log_path
        self.start_time = time.monotonic()
        self.active_clients = 0
        self.lock = threading.Lock()
        self.log_path.touch(exist_ok=True)
        
    # Loads host metadata from the local JSON inventory file if it exists.
    def _load_inventory(self) -> dict:
        if not self.inventory_path.exists():
            return {}
        with self.inventory_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    # Appends a timestamped diagnostic note entry to the log file in a thread-safe way.
    def _append_log(self, note: str, client_addr: tuple[str, int]) -> dict:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "client": f"{client_addr[0]}:{client_addr[1]}",
            "note": note,
        }
        with self.lock:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        return entry

    # Reads the most recent log entries from disk up to the requested limit.
    def _get_logs(self, limit: int) -> list[dict]:
        with self.lock:
            lines = self.log_path.read_text(encoding="utf-8").splitlines()
        recent = lines[-limit:] if limit > 0 else lines
        return [json.loads(line) for line in recent if line.strip()]

    # Parses a JSON request message, validates inputs, and dispatches supported commands.
    def handle_request(self, raw_message: str, client_addr: tuple[str, int]) -> dict:
        try:
            req = json.loads(raw_message)
        except json.JSONDecodeError:
            return {"request_id": None, "status": "error", "error": "Invalid JSON payload"}

        if not isinstance(req, dict):
            return {"request_id": None, "status": "error", "error": "Request must be a JSON object"}

        req_id = req.get("request_id")
        command = req.get("command")
        payload = req.get("payload") or {}

        if not isinstance(payload, dict):
            return {"request_id": req_id, "status": "error", "error": "Payload must be an object"}

        if command in ("PING", "STATUS"):
            with self.lock:
                active = self.active_clients
            uptime_sec = round(time.monotonic() - self.start_time, 2)
            return {
                "request_id": req_id,
                "status": "ok",
                "data": {
                    "health": "healthy",
                    "uptime_seconds": uptime_sec,
                    "active_connections": active,
                },
            }

        if command == "LOOKUP_HOST":
            host_key = payload.get("host")
            if not host_key or not isinstance(host_key, str):
                return {"request_id": req_id, "status": "error", "error": "Missing 'host' string in payload"}
            inventory = self._load_inventory()
            record = inventory.get(host_key)
            if not record:
                return {"request_id": req_id, "status": "not_found", "error": f"Host '{host_key}' not found"}
            return {"request_id": req_id, "status": "ok", "data": {"host": host_key, **record}}

        if command == "LOG_NOTE":
            note = payload.get("note")
            if not note or not isinstance(note, str) or not note.strip():
                return {"request_id": req_id, "status": "error", "error": "Missing non-empty 'note' string"}
            entry = self._append_log(note.strip(), client_addr)
            return {"request_id": req_id, "status": "ok", "data": entry}

        if command == "GET_LOGS":
            limit = payload.get("limit", 10)
            if not isinstance(limit, int) or limit < 1 or limit > 100:
                return {"request_id": req_id, "status": "error", "error": "'limit' must be an integer between 1 and 100"}
            entries = self._get_logs(limit)
            return {"request_id": req_id, "status": "ok", "data": {"count": len(entries), "entries": entries}}

        return {"request_id": req_id, "status": "error", "error": f"Unsupported command '{command}'"}

    # Handles a single connected client over TCP, framing newline-delimited JSON messages.
    def _client_worker(self, conn: socket.socket, addr: tuple[str, int]) -> None:
        with self.lock:
            self.active_clients += 1
        buffer = ""
        try:
            with conn:
                while True:
                    chunk = conn.recv(4096)
                    if not chunk:
                        break
                    buffer += chunk.decode("utf-8")
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        if not line.strip():
                            continue
                        response = self.handle_request(line, addr)
                        wire = (json.dumps(response) + "\n").encode("utf-8")
                        conn.sendall(wire)
        except OSError as exc:
            print(f"[WARN] Socket error with {addr}: {exc}")
        finally:
            with self.lock:
                self.active_clients -= 1

    # Binds the listening TCP socket and spawns a worker thread for each accepted client.
    def serve_forever(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind((self.host, self.port))
            srv.listen()
            print(f"[LISTENING] TCP Diagnostic Server on {self.host}:{self.port}")
            while True:
                conn, addr = srv.accept()
                threading.Thread(target=self._client_worker, args=(conn, addr), daemon=True).start()


# Parses CLI flags and starts the diagnostic server loop.
def main() -> None:
    parser = argparse.ArgumentParser(description="TCP Network Diagnostic Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5050)
    parser.add_argument("--inventory", type=Path, default=Path("hosts_inventory.json"))
    parser.add_argument("--log-file", type=Path, default=Path("diagnostic_notes.jsonl"))
    args = parser.parse_args()

    DiagnosticServer(args.host, args.port, args.inventory, args.log_file).serve_forever()


if __name__ == "__main__":
    main()
