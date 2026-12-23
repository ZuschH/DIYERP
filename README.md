# ERP Framework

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

## PostgreSQL

Production database values are configured through environment variables. `.env.example` lists the expected variables. Credentials must never be committed to the repository.

## Testing

```powershell
python manage.py check
python manage.py test
```

## Architecture and AddOns

Architecture and integration rules are documented in `docs/`. The [AddOn Rules](docs/ADDONS.md) are mandatory for optional extensions. Technical documentation is written in US-English.
