from datetime import datetime, timezone


def utcnow():
    """UTC sem tzinfo: compatível com o que já está gravado e com o formato das respostas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)
