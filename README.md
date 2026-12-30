# Chrony NTP Monitor

A small read-only web dashboard for an Ubuntu server running Chrony. It uses only Python's standard library and system commands; no pip packages are required.

## Install

```bash
unzip ntp-monitor.zip
cd ntp-monitor
sudo bash install.sh
```

Open `http://SERVER-IP:80`.

## Useful commands

```bash
systemctl status ntp-monitor
journalctl -u ntp-monitor -f
curl -s http://127.0.0.1:80/api/status
```

## Configuration

Edit `/opt/ntp-monitor/config.ini`:

```ini
[web]
listen = 0.0.0.0
port = 80
refresh_seconds = 5
```

Restart after changing configuration:

```bash
systemctl restart ntp-monitor
```

## Security

The dashboard is read-only and has no login/authentication. Do not expose it directly to the Internet. Restrict TCP/8080 to your management subnet using your firewall, or put it behind an authenticated reverse proxy.

## Client count note

The client count is the number of entries currently returned by `chronyc clients`, not a permanent count of every unique machine that has ever synchronized. Chrony's client statistics may be affected by its client logging/retention configuration and by whether clients have recently contacted the server.
