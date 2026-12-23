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

Production secrets such as `DJANGO_SECRET_KEY` and `DB_PASSWORD` must be provided exclusively through the environment or a secret store.

Password reset and system notifications additionally require `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL`. During local development, the console backend can be used to print emails in the terminal.
