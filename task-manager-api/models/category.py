import re

from sqlalchemy import func, select

from database import db, transaction
from models.task import Task
from utils.helpers import utcnow

DEFAULT_COLOR = '#000000'
COLOR_PATTERN = re.compile(r'#[0-9a-fA-F]{6}')


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    @staticmethod
    def is_valid_color(color):
        return isinstance(color, str) and COLOR_PATTERN.fullmatch(color) is not None

    @classmethod
    def find(cls, category_id):
        return db.session.get(cls, category_id)

    @classmethod
    def list_with_task_count(cls):
        return db.session.execute(
            select(cls, func.count(Task.id))
            .outerjoin(Task, Task.category_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        ).all()

    @classmethod
    def create(cls, **fields):
        category = cls(**fields)
        with transaction('Erro ao criar categoria'):
            db.session.add(category)
        return category

    def update(self, **fields):
        with transaction('Erro ao atualizar'):
            for field, value in fields.items():
                setattr(self, field, value)

    def delete(self):
        """As tasks da categoria são mantidas, sem categoria."""
        with transaction('Erro ao deletar'):
            db.session.delete(self)
