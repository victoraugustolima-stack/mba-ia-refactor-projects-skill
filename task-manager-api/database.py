import sqlite3
from contextlib import contextmanager

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from utils.errors import PersistenceError

db = SQLAlchemy()


@event.listens_for(Engine, 'connect')
def enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        dbapi_connection.execute('PRAGMA foreign_keys = ON')


@contextmanager
def transaction(failure_message):
    """Commit no sucesso; em qualquer erro, rollback."""
    try:
        yield
        db.session.commit()
    except SQLAlchemyError as error:
        db.session.rollback()
        raise PersistenceError(failure_message) from error
    except Exception:
        db.session.rollback()
        raise
