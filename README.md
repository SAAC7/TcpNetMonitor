# Overview

As a software engineer, I built this project to deepen my practical understanding of network socket programming, stream framing over TCP, structured message serialization, and concurrent request handling in Python.
**TcpNetMonitor** is a client-server network diagnostic and service monitoring tool built in Python. The server listens for incoming connections, reports health and active connection metrics, queries a local host inventory file (`hosts_inventory.json`), and appends or retrieves timestamped diagnostic notes from a local log file (`diagnostic_notes.jsonl`). The interactive client connects to the server, sends structured commands, and displays JSON responses in the terminal.
### How to Run and Use
1. Start the TCP server in a terminal:
```bash
python server.py --host 127.0.0.1 --port 5050 --inventory hosts_inventory.json --log-file diagnostic_notes.jsonl
```
2. Start the client in a second terminal:
```bash
python client.py --host 127.0.0.1 --port 5050
```
3. Run interactive commands from the client prompt:
        
* status — Returns server health, uptime in seconds, and active client connections.        
* lookup <host> — Looks up endpoint metadata (IP, port, role, and notes) from hosts_inventory.json.                  
* log <note> — Appends a timestamped diagnostic note to diagnostic_notes.jsonl.
* logs [limit] — Retrieves recent diagnostic log entries (defaults to 5).
* quit — Closes the client connection cleanly.

My purpose for writing this software was to practice building a reliable, protocol-driven network service from scratch and verify how two separate processes exchange structured state over a network connection.

[Software Demo Video](http://youtube.link.goes.here)

# Network Communication

This application uses a Client-Server architecture (server.py accepts connections and processes requests; client.py initiates connections and sends commands).

Communication runs over TCP (SOCK_STREAM), defaulting to host 127.0.0.1 and port 5050 (both configurable via --host and --port command-line arguments).

Messages are exchanged as newline-delimited JSON (NDJSON) encoded in UTF-8 (\n separates individual messages across the TCP byte stream):

    Request format: {"request_id": "<id>", "command": "<COMMAND>", "payload": { ... }}\n

    Response format: {"request_id": "<id>", "status": "ok | error | not_found", "data": { ... }}\n
# Development Environment

This project was developed using Visual Studio Code, a local terminal environment (and optional Linux VM/loopback setup for testing multiple endpoints), and Git / GitHub for version control.

It is written in Python 3 using Python standard library modules:

    socket and threading for TCP server/client sockets and concurrent client handling

    json for serializing and parsing request/response payloads and local inventory/log records

    argparse, pathlib, time, datetime, and uuid for CLI options, file paths, uptime/timestamps, and request correlation IDs

# Useful Websites

{Make a list of websites that you found helpful in this project}
* [Python Socket Programming HOWTO](https://docs.python.org/3/howto/sockets.html)
* [Python socket Module Documentation](https://docs.python.org/3/library/socket.html)
* [Python json Module Documentation](https://docs.python.org/3/library/json.html)

# Future Work
* Add TLS encryption (ssl module) to protect diagnostic traffic between client and server.
* Add a command that performs live TCP reachability/latency checks against target hosts and ports.
* Implement structured logging rotation and automated unit/integration tests for edge cases.
<ElicitationsGroup message="¿Qué te gustaría preparar a continuación?">
  <Elicitation label="Crear plantilla de time_log.md para el sprint" query="Crea una plantilla limpia de time_log.md con columnas Date, Type of work, Brief description y Time spent para mi proyecto TcpNetMonitor de 20 horas."/>
  <Elicitation label="Revisar el guion del video demo de 4-5 minutos" query="Ayúdame a estructurar un guion minuto a minuto para el video demo de 4-5 minutos mostrando server.py, client.py y el código."/>
</ElicitationsGroup>

