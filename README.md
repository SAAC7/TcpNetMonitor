# Overview

As a software engineer, I wanted to understand what actually happens on the wire: how a TCP byte stream is split into messages, how two processes agree on a protocol, and how a server handles several clients at once.

**TcpNetMonitor** is a client-server network diagnostic tool written in Python. The server listens for TCP connections and answers structured requests: it reports its health, uptime and active connections, looks up endpoint metadata in a local inventory file (`hosts_inventory.json`), and stores and retrieves timestamped diagnostic notes in a local log file (`diagnostic_notes.jsonl`). The interactive client sends commands typed by the user and prints the JSON responses.

**How to run** (Python 3.10+, no extra packages):

```bash
# Terminal 1: start the server
python server.py --host 127.0.0.1 --port 5050 --inventory hosts_inventory.json --log-file diagnostic_notes.jsonl

# Terminal 2: start the client
python client.py --host 127.0.0.1 --port 5050
```

Server options: `--host` (default `127.0.0.1`), `--port` (default `5050`), `--inventory` (JSON inventory file, default `hosts_inventory.json`) and `--log-file` (notes log, default `diagnostic_notes.jsonl`). Client options: `--host` and `--port`.

Client commands: `status`, `lookup <host>`, `log <note>`, `logs [limit]`, `quit`.
To test across a VM or another machine, start the server with `--host 0.0.0.0` and point the client's `--host` at the server's IP.

My purpose was to build a small, reliable, protocol-driven network service from scratch and see two separate programs exchange structured data over a real connection.

[Software Demo Video](http://youtube.link.goes.here)

# Network Communication

**Architecture:** Client-Server. The server starts one thread per client and uses a lock to protect the log file and the connection counter.

**Transport:** TCP. The default address is `127.0.0.1` and the default port is `5050`; both can be changed with `--host` and `--port`.

**Message format:** newline-delimited JSON (NDJSON) in UTF-8. Each message is one JSON line ending in `\n`, which lets both sides find message boundaries in the TCP stream.

Request:

```json
{"request_id": "3f9a1c2e", "command": "LOOKUP_HOST", "payload": {"host": "web-edge"}}
```

Response:

```json
{"request_id": "3f9a1c2e", "status": "ok", "data": {"host": "web-edge", "ip": "10.0.1.10", "port": 443}}
```

Commands: `STATUS` (alias `PING`), `LOOKUP_HOST`, `LOG_NOTE`, `GET_LOGS`. The `status` field is `ok`, `error` or `not_found`; errors include an `error` message instead of `data`.

# Development Environment

Developed on Linux with Visual Studio Code, a terminal, and Git/GitHub, testing client and server on loopback and in a VM.

Written in Python 3 using only the standard library: `socket` and `threading` (networking and concurrency), `json` (messages and data files), `argparse` and `pathlib` (CLI and paths), and `time`, `datetime` and `uuid` (uptime, timestamps, request IDs).

# Useful Websites

* [Socket Programming HOWTO](https://docs.python.org/3/howto/sockets.html)
* [socket module documentation](https://docs.python.org/3/library/socket.html)
* [json module documentation](https://docs.python.org/3/library/json.html)

# Future Work

* Add TLS encryption with the `ssl` module.
* Add a command for live TCP reachability and latency checks.
* Add a message size limit, connection timeouts, and graceful handling of corrupted data files.
* Add automated tests for edge cases (malformed JSON, abrupt disconnects, concurrent clients).