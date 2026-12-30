#!/usr/bin/env python3
"""Read-only web dashboard for a Chrony NTP server."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import configparser
import json
import re
import subprocess
import time
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
CONFIG = configparser.ConfigParser()
CONFIG.read(BASE_DIR / "config.ini")

HOST = CONFIG.get("web", "listen", fallback="0.0.0.0")
PORT = CONFIG.getint("web", "port", fallback=80)
REFRESH_SECONDS = CONFIG.getint("web", "refresh_seconds", fallback=5)


def run_command(args, timeout=4):
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout, check=False
        )
        if result.returncode != 0:
            message = (result.stderr or result.stdout).strip()
            return None, message or f"Command exited with status {result.returncode}"
        return result.stdout.strip(), None
    except FileNotFoundError:
        return None, "chronyc command not found"
    except subprocess.TimeoutExpired:
        return None, "Command timed out"
    except Exception as exc:
        return None, str(exc)


def parse_key_values(output):
    values = {}
    for line in output.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


def parse_clients(output):
    clients = []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 10:
            continue
        address = parts[0]
        # Skip headings, separators and summary lines.
        if address.lower() in {"hostname", "ip", "address"}:
            continue
        if not (re.match(r"^[0-9a-fA-F:.%]+$", address) or address.lower() == "localhost"):
            continue
        try:
            clients.append({
                "address": address,
                "ntp_requests": int(parts[1]),
                "ntp_dropped": int(parts[2]),
                "ntp_interval": parts[3],
                "ntp_interval_log2": parts[4],
                "ntp_last_seen": parts[5],
                "cmd_requests": int(parts[6]),
                "cmd_dropped": int(parts[7]),
                "cmd_interval": parts[8],
                "cmd_last_seen": parts[9],
            })
        except (ValueError, IndexError):
            # Ignore malformed or version-specific rows rather than failing the dashboard.
            continue
    return clients


def parse_sources(output):
    sources = []
    for line in output.splitlines():
        parts = line.split()
        if len(parts) < 6 or not parts[0].startswith(("^", "=", "#")):
            continue
        sources.append({
            "mode": parts[0][0],
            "state": parts[0][1:],
            "address": parts[1],
            "stratum": parts[2],
            "poll": parts[3],
            "reach": parts[4],
            "last_rx": parts[5],
            "last_sample": " ".join(parts[6:]),
        })
    return sources


def get_status():
    service_out, service_error = run_command(["systemctl", "is-active", "chrony"], timeout=3)
    service_active = service_out == "active"

    tracking_out, tracking_error = run_command(["chronyc", "-n", "tracking"])
    clients_out, clients_error = run_command(["chronyc", "-n", "clients"])
    sources_out, sources_error = run_command(["chronyc", "-n", "sources"])

    tracking = parse_key_values(tracking_out or "")
    clients = parse_clients(clients_out or "")
    sources = parse_sources(sources_out or "")

    leap = tracking.get("Leap status", "Unknown")
    synced = service_active and tracking_out is not None and leap.lower() == "normal"

    return {
        "timestamp": int(time.time()),
        "service": {
            "active": service_active,
            "state": service_out or "unknown",
            "error": service_error,
        },
        "synchronized": synced,
        "tracking": {
            "reference_id": tracking.get("Reference ID", "—"),
            "stratum": tracking.get("Stratum", "—"),
            "ref_time": tracking.get("Ref time (UTC)", "—"),
            "system_time": tracking.get("System time", "—"),
            "last_offset": tracking.get("Last offset", "—"),
            "rms_offset": tracking.get("RMS offset", "—"),
            "root_delay": tracking.get("Root delay", "—"),
            "root_dispersion": tracking.get("Root dispersion", "—"),
            "leap_status": leap,
            "update_interval": tracking.get("Update interval", "—"),
        },
        "clients": clients,
        "client_count": len(clients),
        "ntp_requests_total": sum(c["ntp_requests"] for c in clients),
        "sources": sources,
        "errors": {
            "tracking": tracking_error,
            "clients": clients_error,
            "sources": sources_error,
        },
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/status":
            payload = json.dumps(get_status(), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if path == "/" or path == "/index.html":
            self.serve_file("index.html", "text/html; charset=utf-8")
        elif path == "/style.css":
            self.serve_file("style.css", "text/css; charset=utf-8")
        elif path == "/app.js":
            self.serve_file("app.js", "application/javascript; charset=utf-8")
        else:
            self.send_error(404)

    def serve_file(self, name, content_type):
        data = (BASE_DIR / "web" / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"NTP Monitor listening on {HOST}:{PORT}", flush=True)
    server.serve_forever()
