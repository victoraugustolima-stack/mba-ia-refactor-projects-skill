from sqlalchemy import or_, select
from sqlalchemy.orm import joinedload

from database import db, transaction
from utils.helpers import utcnow

STATUS_PENDING = 'pending'
STATUS_IN_PROGRESS = 'in_progress'
STATUS_DONE = 'done'
STATUS_CANCELLED = 'cancelled'
VALID_STATUSES = (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_DONE, STATUS_CANCELLED)
CLOSED_STATUSES = (STATUS_DONE, STATUS_CANCELLED)

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200

MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_LIMIT = 2
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}

TAG_SEPARATOR = ','


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(MAX_TITLE_LENGTH), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=STATUS_PENDING)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    # Excluir um usuário exclui as tasks dele; excluir uma categoria só desvincula as tasks.
    user = db.relationship('User', backref=db.backref('tasks', cascade='save-update, merge, delete'))
    category = db.relationship('Category', backref='tasks')

    def is_overdue(self):
        return (
            self.due_date is not None
            and self.due_date < utcnow()
            and self.status not in CLOSED_STATUSES
        )

    def days_overdue(self):
        return (utcnow() - self.due_date).days

    def tag_list(self):
        return self.tags.split(TAG_SEPARATOR) if self.tags else []

    @classmethod
    def overdue_condition(cls):
        """Mesma regra de is_overdue, avaliada pelo banco."""
        return db.and_(cls.due_date < utcnow(), cls.status.not_in(CLOSED_STATUSES))

    @classmethod
    def find(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def list_with_relations(cls):
        return db.session.scalars(
            select(cls)
            .options(joinedload(cls.user), joinedload(cls.category))
            .order_by(cls.id)
        ).all()

    @classmethod
    def list_by_user(cls, user_id):
        return db.session.scalars(select(cls).where(cls.user_id == user_id).order_by(cls.id)).all()

    @classmethod
    def list_overdue(cls):
        return db.session.scalars(select(cls).where(cls.overdue_condition()).order_by(cls.id)).all()

    @classmethod
    def search(cls, text='', status='', priority=None, user_id=None):
        query = select(cls).order_by(cls.id)
        if text:
            pattern = f'%{text}%'
            query = query.where(or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            query = query.where(cls.status == status)
        if priority is not None:
            query = query.where(cls.priority == priority)
        if user_id is not None:
            query = query.where(cls.user_id == user_id)
        return db.session.scalars(query).all()

    @classmethod
    def create(cls, **fields):
        task = cls(**fields)
        with transaction('Erro ao criar task'):
            db.session.add(task)
        return task

    def update(self, **fields):
        with transaction('Erro ao atualizar'):
            for field, value in fields.items():
                setattr(self, field, value)
            self.updated_at = utcnow()

    def delete(self):
        with transaction('Erro ao deletar'):
            db.session.delete(self)
