import hashlib
import hmac
import re

from sqlalchemy import func, select
from werkzeug.security import check_password_hash, generate_password_hash

from database import db, transaction
from models.task import Task
from utils.helpers import utcnow

DEFAULT_ROLE = 'user'
VALID_ROLES = (DEFAULT_ROLE, 'admin', 'manager')
MIN_PASSWORD_LENGTH = 4
LEGACY_MD5_PATTERN = re.compile(r'[0-9a-f]{32}')


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def has_legacy_password(self):
        """Bancos da versão 1.0 guardam MD5 sem salt."""
        return LEGACY_MD5_PATTERN.fullmatch(self.password) is not None

    def check_password(self, password):
        if self.has_legacy_password():
            legacy_hash = hashlib.md5(password.encode(), usedforsecurity=False).hexdigest()
            return hmac.compare_digest(self.password, legacy_hash)
        return check_password_hash(self.password, password)

    def upgrade_legacy_password(self, password):
        """Regrava a senha já conferida com o hash atual."""
        if self.has_legacy_password():
            self.update(password=password)

    @classmethod
    def find(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def find_by_email(cls, email):
        return db.session.scalars(select(cls).where(cls.email == email)).first()

    @classmethod
    def list_with_task_count(cls):
        return db.session.execute(
            select(cls, func.count(Task.id))
            .outerjoin(Task, Task.user_id == cls.id)
            .group_by(cls.id)
            .order_by(cls.id)
        ).all()

    @classmethod
    def create(cls, password, **fields):
        user = cls(**fields)
        user.set_password(password)
        with transaction('Erro ao criar usuário'):
            db.session.add(user)
        return user

    def update(self, password=None, **fields):
        with transaction('Erro ao atualizar'):
            if password is not None:
                self.set_password(password)
            for field, value in fields.items():
                setattr(self, field, value)

    def delete(self):
        """Remove também as tasks do usuário, na mesma transação."""
        with transaction('Erro ao deletar'):
            db.session.delete(self)
