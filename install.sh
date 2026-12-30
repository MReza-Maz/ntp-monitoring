#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="/opt/ntp-monitor"
SERVICE_FILE="/etc/systemd/system/ntp-monitor.service"

if [[ $EUID -ne 0 ]]; then
  echo "Run this installer as root: sudo bash install.sh" >&2
  exit 1
fi

if ! command -v chronyc >/dev/null 2>&1; then
  echo "chronyc was not found. Install Chrony first: apt install chrony" >&2
  exit 1
fi

install -d -m 0755 "$INSTALL_DIR" "$INSTALL_DIR/web"
install -m 0644 "$SOURCE_DIR/app.py" "$INSTALL_DIR/app.py"
install -m 0644 "$SOURCE_DIR/config.ini" "$INSTALL_DIR/config.ini"
install -m 0644 "$SOURCE_DIR/web/index.html" "$INSTALL_DIR/web/index.html"
install -m 0644 "$SOURCE_DIR/web/style.css" "$INSTALL_DIR/web/style.css"
install -m 0644 "$SOURCE_DIR/web/app.js" "$INSTALL_DIR/web/app.js"
install -m 0644 "$SOURCE_DIR/ntp-monitor.service" "$SERVICE_FILE"

systemctl daemon-reload
systemctl enable --now ntp-monitor.service

echo
echo "Installed. Dashboard: http://<NTP-SERVER-IP>:80"
echo "Check status: systemctl status ntp-monitor"
echo "Logs: journalctl -u ntp-monitor -f"
echo "Configure access in /opt/ntp-monitor/config.ini"
