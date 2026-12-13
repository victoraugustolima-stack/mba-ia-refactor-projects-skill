"""Consultas agregadas usadas pelas estatísticas e pelos relatórios."""
from datetime import timedelta

from sqlalchemy import case, func, select

from database import db
from models.category import Category
from models.task import (
    HIGH_PRIORITY_LIMIT, PRIORITY_LABELS, STATUS_DONE, VALID_STATUSES, Task,
)
from models.user import User
from utils.helpers import calculate_percentage, utcnow

RECENT_ACTIVITY_WINDOW = timedelta(days=7)


def _count(entity, *conditions):
    return db.session.scalar(select(func.count(entity.id)).where(*conditions))


def _count_tasks_by(column, *conditions):
    rows = db.session.execute(
        select(column, func.count(Task.id)).where(*conditions).group_by(column)
    )
    return {value: total for value, total in rows}


def tasks_by_status(*conditions):
    counts = _count_tasks_by(Task.status, *conditions)
    return {status: counts.get(status, 0) for status in VALID_STATUSES}


def tasks_by_priority():
    counts = _count_tasks_by(Task.priority)
    return {label: counts.get(priority, 0) for priority, label in PRIORITY_LABELS.items()}


def task_statistics(user_id=None):
    conditions = [] if user_id is None else [Task.user_id == user_id]
    total = _count(Task, *conditions)
    by_status = tasks_by_status(*conditions)
    return {
        'total': total,
        'by_status': by_status,
        'overdue': _count(Task, Task.overdue_condition(), *conditions),
        'completion_rate': calculate_percentage(by_status[STATUS_DONE], total),
    }


def count_high_priority(user_id):
    return _count(Task, Task.user_id == user_id, Task.priority <= HIGH_PRIORITY_LIMIT)


def overview():
    return {
        'total_tasks': _count(Task),
        'total_users': _count(User),
        'total_categories': _count(Category),
    }


def recent_activity():
    window_start = utcnow() - RECENT_ACTIVITY_WINDOW
    return {
        'tasks_created_last_7_days': _count(Task, Task.created_at >= window_start),
        'tasks_completed_last_7_days': _count(
            Task, Task.status == STATUS_DONE, Task.updated_at >= window_start
        ),
    }


def user_productivity():
    completed_tasks = func.count(case((Task.status == STATUS_DONE, Task.id)))
    rows = db.session.execute(
        select(User.id, User.name, func.count(Task.id), completed_tasks)
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
        .order_by(User.id)
    )
    return [
        {
            'user_id': user_id,
            'user_name': user_name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': calculate_percentage(completed, total),
        }
        for user_id, user_name, total, completed in rows
    ]
