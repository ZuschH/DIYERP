# Deployment on Debian Linux

The application provides a WSGI application through `config/wsgi.py`. Apache or nginx can be placed in front of it for TLS termination and reverse-proxy access.

## Basic procedure

1. Deploy the project to a dedicated directory on the application server.
2. Create a virtual environment and run `pip install -e .`.
3. Configure the PostgreSQL environment variables.
4. Run `python manage.py migrate`.
5. Run `python manage.py collectstatic --noinput`.
6. Start the WSGI application through a dedicated Gunicorn or mod_wsgi process.
7. Proxy Apache or nginx to that process or socket.

## Replaceable infrastructure

The web server is interchangeable for Django:

- Apache + mod_wsgi or Apache + Gunicorn
- nginx + Gunicorn
- Any other Debian-compatible reverse proxy

The database is selected through `DB_ENGINE` and its related environment variables. PostgreSQL remains the preferred production database. MariaDB/MySQL require a separate compatibility test and the appropriate Django database backend. Install the MySQL/MariaDB driver with `pip install -e ".[mysql]"`.

## Before production startup

```bash
python manage.py check --deploy
python manage.py migrate
python manage.py collectstatic --noinput
```

The `/health/` endpoint can then be used for monitoring and reverse-proxy checks.

## Minimal OS installers

The repository includes two bootstrap paths:

- `deployment/build_deb.sh` builds a self-contained Debian package. Run it on Debian or another system with `dpkg-deb` and `rsync`, then install the result with `apt install ./dist/erp-framework_1.0.0_all.deb`.
- `deployment/install_manjaro.sh` installs directly on a minimal Manjaro system. Set `REPO_URL` when the application is not already present in `APP_DIR`.

Both installers create the dedicated `erp` service account, a Python virtual environment, the database schema, static assets, default roles, and a systemd service. They create `.env` from `.env.example` only when no `.env` exists. Review the generated environment file and configure PostgreSQL, HTTPS, and SMTP before starting the service.

Production secrets such as `DJANGO_SECRET_KEY` and `DB_PASSWORD` must be provided exclusively through the environment or a secret store.

## Security warnings before go-live

`manage.py check --deploy` must be run with the production environment loaded. The development defaults intentionally produce warnings. Before exposing the application through HTTPS, resolve the following items:

- set `DJANGO_DEBUG=0`;
- provide a long, unique `DJANGO_SECRET_KEY`;
- set `DJANGO_SECURE_COOKIES=true` so session and CSRF cookies are secure;
- enable `SECURE_SSL_REDIRECT` at Django or enforce the equivalent redirect in the reverse proxy;
- configure HSTS only after HTTPS is confirmed to work correctly;
- set trusted hosts and CSRF origins for the real hostnames.

HSTS should be enabled deliberately. Once browsers cache an HSTS policy, an incorrect hostname or certificate configuration can make recovery difficult.

Password reset and system notifications additionally require `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL`. During local development, the console backend can be used to print emails in the terminal.
