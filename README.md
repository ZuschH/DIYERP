# ERP Framework

Release: **1.0.0**

Modular Django foundation for the ERP application.

## Local development

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python manage.py migrate
python manage.py setup_roles
python manage.py runserver
```

## Initial setup

```powershell
python manage.py createsuperuser
python manage.py setup_roles
```

## Production configuration

Production values are configured through environment variables or the protected System Configuration page. Credentials must never be committed to the repository.

At minimum, production deployments should define:

```text
DJANGO_SECRET_KEY=<long-random-secret>
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=<hostnames>
DJANGO_CSRF_TRUSTED_ORIGINS=https://<hostname>
DJANGO_SECURE_COOKIES=true
DB_ENGINE=django.db.backends.postgresql
DB_NAME=<database>
DB_USER=<user>
DB_PASSWORD=<password>
DB_HOST=<host>
DB_PORT=5432
```

When HTTPS terminates at the application or reverse proxy, also configure secure cookies, SSL redirect and HSTS according to the proxy topology.

## Testing

```powershell
python manage.py check
python manage.py check --deploy
python manage.py makemigrations --check --dry-run
python manage.py test
```

## Release procedure

```bash
python manage.py migrate
python manage.py collectstatic --noinput
systemctl restart erp-framework.service
```

The `v1.0.0` release is created only after the complete test suite passes, no migrations are pending, and the production environment has been reviewed.

## License

ERP Framework is released under the [MIT License](LICENSE).

## Architecture and AddOns

Architecture and integration rules are documented in `docs/`. The [AddOn Rules](docs/ADDONS.md) are mandatory for optional extensions. Technical documentation is written in US-English.

For day-to-day operation, start with the [User Guide](docs/USER_GUIDE.md). It covers sign-in, tenants, Contacts, Companies, system configuration, passwords, and translation mode.
