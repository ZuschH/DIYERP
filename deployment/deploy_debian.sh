#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/erp-framework}"
APP_USER="${APP_USER:-erp}"

if [[ "${EUID}" -ne 0 ]]; then
    echo "Run this script as root." >&2
    exit 1
fi

cd "${APP_DIR}"

if [[ -n "$(sudo -u "${APP_USER}" git status --porcelain)" ]]; then
    echo "Deployment aborted: local changes exist in ${APP_DIR}." >&2
    echo "Review them with:" >&2
    echo "  sudo -u ${APP_USER} git -C ${APP_DIR} status --short" >&2
    echo "Commit, stash, or restore them before deploying." >&2
    exit 1
fi

echo "Updating source from GitHub..."
sudo -u "${APP_USER}" git pull --rebase origin main

echo "Compiling translation catalogs..."
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/python" "${APP_DIR}/manage.py" compilemessages

echo "Applying database migrations..."
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/python" "${APP_DIR}/manage.py" migrate --noinput

echo "Collecting static files..."
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/python" "${APP_DIR}/manage.py" collectstatic --noinput

chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}/locale"

echo "Restarting ERP Framework..."
systemctl restart erp-framework.service

echo "Deployment completed."
