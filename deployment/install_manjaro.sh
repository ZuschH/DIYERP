#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="${APP_NAME:-erp-framework}"
APP_USER="${APP_USER:-erp}"
APP_GROUP="${APP_GROUP:-erp}"
APP_DIR="${APP_DIR:-/opt/${APP_NAME}}"
VENV_DIR="${VENV_DIR:-${APP_DIR}/.venv}"
REPO_URL="${REPO_URL:-}"
PYTHON_BIN="${PYTHON_BIN:-python}"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this installer as root or through sudo." >&2
  exit 1
fi

pacman -Sy --needed --noconfirm ca-certificates git gettext python python-pip base-devel

if ! getent group "${APP_GROUP}" >/dev/null; then groupadd --system "${APP_GROUP}"; fi
if ! id "${APP_USER}" >/dev/null 2>&1; then
  useradd --system --gid "${APP_GROUP}" --home-dir "${APP_DIR}" --create-home --shell /usr/bin/nologin "${APP_USER}"
fi

if [[ -n "${REPO_URL}" && ! -d "${APP_DIR}/.git" ]]; then
  install -d -o "${APP_USER}" -g "${APP_GROUP}" "$(dirname "${APP_DIR}")"
  git clone "${REPO_URL}" "${APP_DIR}"
fi
if [[ ! -f "${APP_DIR}/manage.py" ]]; then
  echo "Application directory does not contain manage.py: ${APP_DIR}" >&2
  exit 1
fi

chown -R "${APP_USER}:${APP_GROUP}" "${APP_DIR}"
runuser -u "${APP_USER}" -- "${PYTHON_BIN}" -m venv "${VENV_DIR}"
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/pip" install --upgrade pip wheel
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/pip" install -e "${APP_DIR}"
install -d -o "${APP_USER}" -g "${APP_GROUP}" "${APP_DIR}/staticfiles" "${APP_DIR}/media" "${APP_DIR}/var"

if [[ -f "${APP_DIR}/.env.example" && ! -f "${APP_DIR}/.env" ]]; then
  install -o "${APP_USER}" -g "${APP_GROUP}" -m 0600 "${APP_DIR}/.env.example" "${APP_DIR}/.env"
  echo "Review ${APP_DIR}/.env before starting the service."
fi

runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" migrate --noinput
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" setup_roles
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" collectstatic --noinput
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" compilemessages || true

cat > "/etc/systemd/system/${APP_NAME}.service" <<EOF
[Unit]
Description=ERP Framework Django application
After=network.target

[Service]
Type=simple
User=${APP_USER}
Group=${APP_GROUP}
WorkingDirectory=${APP_DIR}
EnvironmentFile=${APP_DIR}/.env
ExecStart=${VENV_DIR}/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3 --access-logfile - --error-logfile -
ExecReload=/bin/kill -HUP \$MAINPID
Restart=on-failure
RestartSec=5
PrivateTmp=true
ProtectSystem=full
ProtectHome=true

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable "${APP_NAME}.service"
echo "Installation prepared. Configure ${APP_DIR}/.env, then run: systemctl start ${APP_NAME}.service"
