# Infrastructure Compatibility

## Operating systems

| Environment | Status |
|---|---|
| Debian Linux | Target platform |
| Windows | Development environment |

## Web and application servers

| Combination | Status |
|---|---|
| nginx + Gunicorn | Planned |
| Apache + Gunicorn | Planned |
| Apache + mod_wsgi | Possible, requires separate testing |

## Databases

| Database | Status |
|---|---|
| PostgreSQL | Reference system |
| MariaDB | Possible, requires separate testing |
| MySQL | Possible, requires separate testing |
| SQLite | Local development and tests |

The application uses Django abstractions and business modules must not contain database-specific SQL assumptions. Before production approval for an alternative database, migrations, constraints, indexes, transactions, and search behavior must be tested against the actual backend.
