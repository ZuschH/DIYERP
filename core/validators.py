import re

from django.core.exceptions import ValidationError


def validate_password_policy(value):
    if len(value) < 12:
        raise ValidationError("Password must contain at least 12 characters.")
    if any(character.isspace() or ord(character) < 32 or ord(character) == 127 for character in value):
        raise ValidationError("Password must not contain whitespace or control characters.")
    if not re.search(r"[a-z]", value):
        raise ValidationError("Password must contain a lowercase letter.")
    if not re.search(r"[A-Z]", value):
        raise ValidationError("Password must contain an uppercase letter.")
    if not re.search(r"[0-9]", value):
        raise ValidationError("Password must contain a number.")
    if not re.search(r"[^A-Za-z0-9]", value):
        raise ValidationError("Password must contain a special character.")


class PasswordPolicyValidator:
    def validate(self, password, user=None):
        validate_password_policy(password)

    def get_help_text(self):
        return "Your password must be at least 12 characters and contain upper/lowercase letters, a number, and a special character."
