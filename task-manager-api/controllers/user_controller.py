import logging

from controllers.request_data import json_object
from middlewares.auth import ensure_admin, issue_token
from models.task import Task
from models.user import DEFAULT_ROLE, MIN_PASSWORD_LENGTH, VALID_ROLES, User
from utils.errors import (
    ConflictError, ForbiddenError, NotFoundError, UnauthorizedError, ValidationError,
)
from utils.validators import validate_email, validate_name

logger = logging.getLogger(__name__)


def _find_user(user_id):
    user = User.find(user_id)
    if user is None:
        raise NotFoundError('Usuário não encontrado')
    return user


def _ensure_email_available(email, owner_id=None):
    existing = User.find_by_email(email)
    if existing is not None and existing.id != owner_id:
        raise ConflictError('Email já cadastrado')


def _validate_password(password, too_short_message):
    if not isinstance(password, str):
        raise ValidationError('Senha inválida')
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(too_short_message)
    return password


def _validate_role(role):
    if role not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return role


def _validate_active(active):
    if active is not None and active not in (True, False):
        raise ValidationError('Valor de active inválido')
    return active


def list_users():
    return User.list_with_task_count(), 200


def get_user(user_id):
    user = _find_user(user_id)
    return (user, Task.list_by_user(user_id)), 200


def create_user():
    data = json_object()
    name = validate_name(data.get('name'))
    if not data.get('email'):
        raise ValidationError('Email é obrigatório')
    if not data.get('password'):
        raise ValidationError('Senha é obrigatória')
    email = validate_email(data['email'])
    password = _validate_password(
        data['password'], f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres'
    )
    _ensure_email_available(email)
    role = _validate_role(data.get('role', DEFAULT_ROLE))
    if role != DEFAULT_ROLE:
        ensure_admin()

    user = User.create(name=name, email=email, password=password, role=role)
    logger.info('Usuário criado id=%s', user.id)
    return user, 201


def update_user(user_id):
    user = _find_user(user_id)
    data = json_object()
    changes = {}
    if 'name' in data:
        changes['name'] = validate_name(data['name'])
    if 'email' in data:
        changes['email'] = validate_email(data['email'])
        _ensure_email_available(changes['email'], owner_id=user_id)
    if 'password' in data:
        changes['password'] = _validate_password(data['password'], 'Senha muito curta')
    if 'role' in data:
        changes['role'] = _validate_role(data['role'])
    if 'active' in data:
        changes['active'] = _validate_active(data['active'])

    user.update(**changes)
    logger.info('Usuário atualizado id=%s', user_id)
    return user, 200


def delete_user(user_id):
    _find_user(user_id).delete()
    logger.info('Usuário deletado id=%s', user_id)
    return {'message': 'Usuário deletado com sucesso'}, 200


def list_user_tasks(user_id):
    _find_user(user_id)
    return Task.list_by_user(user_id), 200


def login():
    data = json_object()
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        raise ValidationError('Email e senha são obrigatórios')
    if not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError('Dados inválidos')

    user = User.find_by_email(email)
    if user is None or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')

    user.upgrade_legacy_password(password)
    return (user, issue_token(user.id)), 200
