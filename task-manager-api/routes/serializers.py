"""Formato das respostas. Só entram os campos listados aqui."""


def _date_or_none(value):
    return str(value) if value else None


def task_view(task):
    return {
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'user_id': task.user_id,
        'category_id': task.category_id,
        'created_at': str(task.created_at),
        'updated_at': str(task.updated_at),
        'due_date': _date_or_none(task.due_date),
        'tags': task.tag_list(),
    }


def task_detail_view(task):
    return {**task_view(task), 'overdue': task.is_overdue()}


def task_list_view(task):
    return {
        **task_detail_view(task),
        'user_name': task.user.name if task.user else None,
        'category_name': task.category.name if task.category else None,
    }


def user_task_view(task):
    return {
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'created_at': str(task.created_at),
        'due_date': _date_or_none(task.due_date),
        'overdue': task.is_overdue(),
    }


def overdue_task_view(task):
    return {
        'id': task.id,
        'title': task.title,
        'due_date': str(task.due_date),
        'days_overdue': task.days_overdue(),
    }


def task_stats_view(statistics):
    return {
        'total': statistics['total'],
        **statistics['by_status'],
        'overdue': statistics['overdue'],
        'completion_rate': statistics['completion_rate'],
    }


def user_view(user):
    return {
        'id': user.id,
        'name': user.name,
        'email': user.email,
        'role': user.role,
        'active': user.active,
        'created_at': str(user.created_at),
    }


def category_view(category):
    return {
        'id': category.id,
        'name': category.name,
        'description': category.description,
        'color': category.color,
        'created_at': str(category.created_at),
    }


def summary_view(summary):
    overdue_tasks = summary['overdue_tasks']
    return {
        'generated_at': str(summary['generated_at']),
        'overview': summary['overview'],
        'tasks_by_status': summary['tasks_by_status'],
        'tasks_by_priority': summary['tasks_by_priority'],
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [overdue_task_view(task) for task in overdue_tasks],
        },
        'recent_activity': summary['recent_activity'],
        'user_productivity': summary['user_productivity'],
    }


def user_report_view(user, statistics, high_priority):
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': statistics['total'],
            **statistics['by_status'],
            'overdue': statistics['overdue'],
            'high_priority': high_priority,
            'completion_rate': statistics['completion_rate'],
        },
    }
