#!/usr/bin/env python
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    # The managed Windows terminal may deny Django's registry-based color check.
    # Colors are cosmetic; keep management commands usable without that lookup.
    from django.core.management import color
    color.supports_color = lambda *args, **kwargs: False
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()

