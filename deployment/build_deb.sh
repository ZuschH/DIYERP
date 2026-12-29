#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="${APP_NAME:-erp-framework}"
VERSION="${VERSION:-1.0.0}"
ARCH="${ARCH:-all}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${OUT_DIR:-${ROOT_DIR}/dist}"
PACKAGE_DIR="$(mktemp -d)"
trap 'rm -rf "${PACKAGE_DIR}"' EXIT

if [[ "${EUID}" -eq 0 ]]; then
  echo "Do not build the package as root." >&2
  exit 1
fi

command -v dpkg-deb >/dev/null || { echo "dpkg-deb is required." >&2; exit 1; }
command -v rsync >/dev/null || { echo "rsync is required." >&2; exit 1; }

PACKAGE_ROOT="${PACKAGE_DIR}/${APP_NAME}_${VERSION}_${ARCH}"
install -d "${PACKAGE_ROOT}/DEBIAN" "${PACKAGE_ROOT}/opt/${APP_NAME}"

cat > "${PACKAGE_ROOT}/DEBIAN/control" <<EOF
Package: ${APP_NAME}
Version: ${VERSION}
Section: web
Priority: optional
Architecture: ${ARCH}
Depends: python3 (>= 3.12), python3-venv, python3-pip, gettext, ca-certificates, git
Maintainer: ERP Framework maintainers
Description: Modular ERP Framework
 A Django-based modular ERP application with Contacts, Companies, Locations,
 tenant management, translation support, and system configuration.
EOF

rsync -a --delete \
  --exclude='.git' --exclude='.venv' --exclude='dist' --exclude='staticfiles' \
  --exclude='media' --exclude='var' --exclude='*.pyc' --exclude='__pycache__' \
  --exclude='.env' "${ROOT_DIR}/" "${PACKAGE_ROOT}/opt/${APP_NAME}/"

cat > "${PACKAGE_ROOT}/DEBIAN/postinst" <<'EOF'
#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="erp-framework"
APP_USER="erp"
APP_GROUP="erp"
APP_DIR="/opt/${APP_NAME}"
VENV_DIR="${APP_DIR}/.venv"

if ! getent group "${APP_GROUP}" >/dev/null; then groupadd --system "${APP_GROUP}"; fi
if ! id "${APP_USER}" >/dev/null 2>&1; then
  useradd --system --gid "${APP_GROUP}" --home-dir "${APP_DIR}" --create-home --shell /usr/sbin/nologin "${APP_USER}"
fi

chown -R "${APP_USER}:${APP_GROUP}" "${APP_DIR}"
runuser -u "${APP_USER}" -- python3 -m venv "${VENV_DIR}"
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/pip" install --upgrade pip wheel
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/pip" install -e "${APP_DIR}"
install -d -o "${APP_USER}" -g "${APP_GROUP}" "${APP_DIR}/staticfiles" "${APP_DIR}/media" "${APP_DIR}/var"

if [[ ! -f "${APP_DIR}/.env" && -f "${APP_DIR}/.env.example" ]]; then
  install -o "${APP_USER}" -g "${APP_GROUP}" -m 0600 "${APP_DIR}/.env.example" "${APP_DIR}/.env"
fi

runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" migrate --noinput
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" setup_roles
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" collectstatic --noinput
runuser -u "${APP_USER}" -- "${VENV_DIR}/bin/python" "${APP_DIR}/manage.py" compilemessages || true

install -m 0644 "${APP_DIR}/deployment/${APP_NAME}.service" "/etc/systemd/system/${APP_NAME}.service"
systemctl daemon-reload
systemctl enable "${APP_NAME}.service"
echo "${APP_NAME} installed. Review ${APP_DIR}/.env, then run: systemctl start ${APP_NAME}.service"
exit 0
EOF
chmod 0755 "${PACKAGE_ROOT}/DEBIAN/postinst"

install -d "${OUT_DIR}"
dpkg-deb --build --root-owner-group "${PACKAGE_ROOT}" "${OUT_DIR}/${APP_NAME}_${VERSION}_${ARCH}.deb"
echo "Created ${OUT_DIR}/${APP_NAME}_${VERSION}_${ARCH}.deb"
