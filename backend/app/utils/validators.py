from email_validator import validate_email as _validate_email, EmailNotValidError


def validate_email_address(email: str):
    if not email or not isinstance(email, str):
        return None, "Email is required"
    try:
        info = _validate_email(email.strip(), check_deliverability=False)
        return info.normalized, None
    except EmailNotValidError as e:
        return None, str(e)


def validate_password_strength(password: str):
    if not password or not isinstance(password, str):
        return "Password is required"
    if len(password) < 8:
        return "Password must be at least 8 characters long"
    if not any(c.isdigit() for c in password):
        return "Password must contain at least one number"
    return None


def parse_positive_int(value, field_name="value", allow_zero=False):
    try:
        val = int(value)
    except (TypeError, ValueError):
        return None, f"{field_name} must be an integer"
    if allow_zero and val < 0:
        return None, f"{field_name} cannot be negative"
    if not allow_zero and val <= 0:
        return None, f"{field_name} must be greater than zero"
    return val, None


def parse_non_negative_float(value, field_name="value"):
    try:
        val = float(value)
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid number"
    if val < 0:
        return None, f"{field_name} cannot be negative"
    return round(val, 2), None
