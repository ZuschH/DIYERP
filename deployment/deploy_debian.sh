#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/erp-framework}"
APP_USER="${APP_USER:-erp}"

if [[ "${EUID}" -ne 0 ]]; then
    echo "Run this script as root." >&2
    exit 1
fi

cd "${APP_DIR}"

echo "Updating source from GitHub..."
sudo -u "${APP_USER}" git pull --rebase origin main

echo "Compiling translation catalogs..."
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/python" "${APP_DIR}/manage.py" compilemessages

echo "Collecting static files..."
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/python" "${APP_DIR}/manage.py" collectstatic --noinput

chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}/locale"

echo "Restarting ERP Framework..."
systemctl restart erp-framework.service

echo "Deployment completed."
