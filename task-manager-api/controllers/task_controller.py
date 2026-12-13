import logging
from datetime import datetime

from flask import request

from controllers.request_data import json_object, optional_int_arg
from models import report
from models.category import Category
from models.task import (
    DEFAULT_PRIORITY, MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH,
    STATUS_PENDING, TAG_SEPARATOR, VALID_STATUSES, Task,
)
from models.user import User
from utils.errors import NotFoundError, ValidationError
from utils.validators import validate_description

logger = logging.getLogger(__name__)

DUE_DATE_FORMAT = '%Y-%m-%d'


def _find_task(task_id):
    task = Task.find(task_id)
    if task is None:
        raise NotFoundError('Task não encontrada')
    return task


def _validate_title(title):
    if title is not None and not isinstance(title, str):
        raise ValidationError('Título inválido')
    if title is None or len(title) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return title


def _validate_status(status):
    if status not in VALID_STATUSES:
        raise ValidationError('Status inválido')
    return status


def _validate_priority(priority):
    is_integer = (
        isinstance(priority, (int, float))
        and not isinstance(priority, bool)
        and priority == priority // 1
    )
    if not is_integer or not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValidationError(f'Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}')
    return int(priority)


def _validate_reference(entity, reference_id, invalid_message, not_found_message):
    """Devolve o id gravado no banco, para nunca referenciar um registro inexistente."""
    if reference_id is None:
        return None
    if isinstance(reference_id, (dict, list)):
        raise ValidationError(invalid_message)
    record = entity.find(reference_id)
    if record is None:
        raise NotFoundError(not_found_message)
    return record.id


def _validate_user_id(user_id):
    return _validate_reference(User, user_id, 'Usuário inválido', 'Usuário não encontrado')


def _validate_category_id(category_id):
    return _validate_reference(
        Category, category_id, 'Categoria inválida', 'Categoria não encontrada'
    )


def _parse_due_date(due_date, error_message):
    if not due_date:
        return None
    try:
        return datetime.strptime(due_date, DUE_DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(error_message) from None


def _parse_tags(tags):
    if isinstance(tags, list) and all(isinstance(tag, str) for tag in tags):
        return TAG_SEPARATOR.join(tags)
    if tags is None or isinstance(tags, str):
        return tags
    raise ValidationError('Tags inválidas')


def list_tasks():
    return Task.list_with_relations(), 200


def get_task(task_id):
    return _find_task(task_id), 200


def create_task():
    data = json_object()
    if not data.get('title'):
        raise ValidationError('Título é obrigatório')

    task = Task.create(
        title=_validate_title(data['title']),
        status=_validate_status(data.get('status', STATUS_PENDING)),
        priority=_validate_priority(data.get('priority', DEFAULT_PRIORITY)),
        user_id=_validate_user_id(data.get('user_id')),
        category_id=_validate_category_id(data.get('category_id')),
        due_date=_parse_due_date(
            data.get('due_date'), 'Formato de data inválido. Use YYYY-MM-DD'
        ),
        description=validate_description(data.get('description', '')),
        tags=_parse_tags(data.get('tags')),
    )
    logger.info('Task criada id=%s', task.id)
    return task, 201


def update_task(task_id):
    task = _find_task(task_id)
    data = json_object()
    validators = {
        'title': _validate_title,
        'status': _validate_status,
        'priority': _validate_priority,
        'user_id': _validate_user_id,
        'category_id': _validate_category_id,
        'due_date': lambda value: _parse_due_date(value, 'Formato de data inválido'),
        'description': validate_description,
        'tags': _parse_tags,
    }
    task.update(**{
        field: validate(data[field]) for field, validate in validators.items() if field in data
    })
    logger.info('Task atualizada id=%s', task_id)
    return task, 200


def delete_task(task_id):
    _find_task(task_id).delete()
    logger.info('Task deletada id=%s', task_id)
    return {'message': 'Task deletada com sucesso'}, 200


def search_tasks():
    tasks = Task.search(
        text=request.args.get('q', ''),
        status=request.args.get('status', ''),
        priority=optional_int_arg('priority', 'Prioridade inválida'),
        user_id=optional_int_arg('user_id', 'Usuário inválido'),
    )
    return tasks, 200


def task_stats():
    return report.task_statistics(), 200
