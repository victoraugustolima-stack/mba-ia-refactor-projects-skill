from models import report
from models.task import Task
from models.user import User
from utils.errors import NotFoundError
from utils.helpers import utcnow


def summary_report():
    summary = {
        'generated_at': utcnow(),
        'overview': report.overview(),
        'tasks_by_status': report.tasks_by_status(),
        'tasks_by_priority': report.tasks_by_priority(),
        'overdue_tasks': Task.list_overdue(),
        'recent_activity': report.recent_activity(),
        'user_productivity': report.user_productivity(),
    }
    return summary, 200


def user_report(user_id):
    user = User.find(user_id)
    if user is None:
        raise NotFoundError('Usuário não encontrado')
    return (user, report.task_statistics(user_id), report.count_high_priority(user_id)), 200
