import hmac
import time
from functools import wraps

from flask import current_app, request
from itsdangerous import URLSafeTimedSerializer

from utils.errors import ForbiddenError

ADMIN_TOKEN_HEADER = 'X-Admin-Token'
LOGIN_TOKEN_SALT = 'login'


def issue_token(user_id):
    """Token assinado com SECRET_KEY; `exp` é o instante de expiração em segundos."""
    config = current_app.config
    serializer = URLSafeTimedSerializer(config['SECRET_KEY'], salt=LOGIN_TOKEN_SALT)
    return serializer.dumps({'user_id': user_id, 'exp': int(time.time()) + config['TOKEN_TTL']})


def ensure_admin():
    """Exige o token administrativo. Sem ADMIN_TOKEN configurado, a proteção fica desligada."""
    expected = current_app.config['ADMIN_TOKEN']
    if expected is None:
        return
    received = request.headers.get(ADMIN_TOKEN_HEADER, '')
    if not hmac.compare_digest(received.encode(), expected.encode()):
        raise ForbiddenError('Acesso negado')


def admin_required(handler):
    @wraps(handler)
    def wrapper(*args, **kwargs):
        ensure_admin()
        return handler(*args, **kwargs)
    return wrapper
