import argparse
import json
import socket
import uuid


class DiagnosticClient:
    # Configures target host, port, socket timeout, and initial connection state.
    def __init__(self, host: str, port: int, timeout: float = 5.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self.buffer = ""

    # Opens a TCP connection to the diagnostic server and resets the receive buffer.
    def connect(self) -> None:
        sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        sock.settimeout(self.timeout)
        self.sock = sock
        self.buffer = ""

    # Closes the active TCP socket if one is open.
    def close(self) -> None:
        if self.sock:
            try:
                self.sock.close()
            finally:
                self.sock = None

    # Sends a JSON request terminated by '\n' and reads back a single JSON response line.
    def send_command(self, command: str, payload: dict | None = None) -> dict:
        if not self.sock:
            raise RuntimeError("Client is not connected")

        request = {
            "request_id": str(uuid.uuid4())[:8],
            "command": command,
            "payload": payload or {},
        }
        wire = (json.dumps(request) + "\n").encode("utf-8")
        self.sock.sendall(wire)

        while "\n" not in self.buffer:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("Server closed connection unexpectedly")
            self.buffer += chunk.decode("utf-8")

        line, self.buffer = self.buffer.split("\n", 1)
        return json.loads(line)


# Runs the interactive command-line loop that translates user input into protocol requests.
def interactive_loop(client: DiagnosticClient) -> None:
    print("Connected. Commands: status | lookup <host> | log <note> | logs [limit] | quit")
    while True:
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting...")
            break

        if not raw:
            continue
        if raw.lower() in ("quit", "exit"):
            break

        parts = raw.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        try:
            if cmd == "status":
                resp = client.send_command("STATUS")
            elif cmd == "lookup":
                resp = client.send_command("LOOKUP_HOST", {"host": arg})
            elif cmd == "log":
                resp = client.send_command("LOG_NOTE", {"note": arg})
            elif cmd == "logs":
                limit = int(arg) if arg else 5
                resp = client.send_command("GET_LOGS", {"limit": limit})
            else:
                print("Unknown local CLI command.")
                continue
            print(json.dumps(resp, indent=2))
        except ValueError:
            print("Invalid limit: must be an integer.")
        except (OSError, ConnectionError, json.JSONDecodeError) as exc:
            print(f"Communication error: {exc}")
            break


# Parses CLI arguments, connects the client, and ensures socket cleanup on exit.
def main() -> None:
    parser = argparse.ArgumentParser(description="TCP Network Diagnostic Client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5050)
    args = parser.parse_args()

    client = DiagnosticClient(args.host, args.port)
    try:
        client.connect()
        interactive_loop(client)
    except OSError as exc:
        print(f"Could not connect to {args.host}:{args.port} -> {exc}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
