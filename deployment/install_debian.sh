#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="${APP_NAME:-erp-framework}"
APP_USER="${APP_USER:-erp}"
APP_GROUP="${APP_GROUP:-erp}"
APP_DIR="${APP_DIR:-/opt/${APP_NAME}}"
VENV_DIR="${VENV_DIR:-${APP_DIR}/.venv}"
REPO_URL="${REPO_URL:-}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run this installer as root or through sudo." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates git gettext libpq-dev postgresql-client python3 python3-venv python3-dev build-essential

if ! getent group "${APP_GROUP}" >/dev/null; then groupadd --system "${APP_GROUP}"; fi
if ! id "${APP_USER}" >/dev/null 2>&1; then useradd --system --gid "${APP_GROUP}" --home-dir "${APP_DIR}" --create-home --shell /usr/sbin/nologin "${APP_USER}"; fi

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
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" -m pip install --upgrade pip wheel
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/pip" install -e "${APP_DIR}"

install -d -o "${APP_USER}" -g "${APP_GROUP}" "${APP_DIR}/locale" "${APP_DIR}/staticfiles" "${APP_DIR}/var"
if [[ -f "${APP_DIR}/.env.example" && ! -f "${APP_DIR}/.env" ]]; then
  install -o "${APP_USER}" -g "${APP_GROUP}" -m 0600 "${APP_DIR}/.env.example" "${APP_DIR}/.env"
  echo "Review ${APP_DIR}/.env before starting the service."
fi

runuser -u "${APP_USER}" -- env DJANGO_SETTINGS_MODULE=config.settings "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" migrate --noinput
runuser -u "${APP_USER}" -- env DJANGO_SETTINGS_MODULE=config.settings "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" setup_roles
runuser -u "${APP_USER}" -- env DJANGO_SETTINGS_MODULE=config.settings "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" collectstatic --noinput
runuser -u "${APP_USER}" -- env DJANGO_SETTINGS_MODULE=config.settings "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" compilemessages

install -m 0644 "${APP_DIR}/deployment/${APP_NAME}.service" "/etc/systemd/system/${APP_NAME}.service"
install -m 0644 "${APP_DIR}/deployment/${APP_NAME}-reload.service" "/etc/systemd/system/${APP_NAME}-reload.service"
install -m 0644 "${APP_DIR}/deployment/${APP_NAME}-reload.path" "/etc/systemd/system/${APP_NAME}-reload.path"
systemctl daemon-reload
systemctl enable "${APP_NAME}.service"
systemctl enable "${APP_NAME}-reload.path"
echo "Installation prepared. Configure ${APP_DIR}/.env, then run: systemctl start ${APP_NAME}.service"
