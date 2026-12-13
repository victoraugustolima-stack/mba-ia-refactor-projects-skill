from flask import Blueprint, jsonify

from controllers import report_controller
from middlewares.auth import admin_required
from routes.serializers import summary_view, user_report_view

report_bp = Blueprint('reports', __name__)


@report_bp.route('/reports/summary', methods=['GET'])
@admin_required
def summary_report():
    summary, status = report_controller.summary_report()
    return jsonify(summary_view(summary)), status


@report_bp.route('/reports/user/<int:user_id>', methods=['GET'])
@admin_required
def user_report(user_id):
    (user, statistics, high_priority), status = report_controller.user_report(user_id)
    return jsonify(user_report_view(user, statistics, high_priority)), status
