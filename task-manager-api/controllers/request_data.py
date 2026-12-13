from flask import request

from utils.errors import ValidationError


def json_object(allow_empty=False):
    """Corpo da requisição como objeto JSON."""
    data = request.get_json()
    if not isinstance(data, dict) or (not data and not allow_empty):
        raise ValidationError('Dados inválidos')
    return data


def optional_int_arg(name, error_message):
    value = request.args.get(name, '')
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError(error_message) from None
