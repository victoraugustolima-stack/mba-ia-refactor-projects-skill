from controllers.request_data import json_object
from models.category import DEFAULT_COLOR, Category
from utils.errors import NotFoundError, ValidationError
from utils.validators import validate_description, validate_name


def _find_category(category_id):
    category = Category.find(category_id)
    if category is None:
        raise NotFoundError('Categoria não encontrada')
    return category


def _validate_color(color):
    if color is not None and not Category.is_valid_color(color):
        raise ValidationError('Cor inválida. Use #RRGGBB')
    return color


def list_categories():
    return Category.list_with_task_count(), 200


def create_category():
    data = json_object()
    category = Category.create(
        name=validate_name(data.get('name')),
        description=validate_description(data.get('description', '')),
        color=_validate_color(data.get('color', DEFAULT_COLOR)),
    )
    return category, 201


def update_category(category_id):
    category = _find_category(category_id)
    data = json_object(allow_empty=True)
    validators = {
        'name': validate_name,
        'description': validate_description,
        'color': _validate_color,
    }
    category.update(**{
        field: validate(data[field]) for field, validate in validators.items() if field in data
    })
    return category, 200


def delete_category(category_id):
    _find_category(category_id).delete()
    return {'message': 'Categoria deletada'}, 200
