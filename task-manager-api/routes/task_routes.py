from flask import Blueprint, jsonify

from controllers import task_controller
from middlewares.auth import admin_required
from routes.serializers import task_detail_view, task_list_view, task_stats_view, task_view

task_bp = Blueprint('tasks', __name__)


@task_bp.route('/tasks', methods=['GET'])
def get_tasks():
    tasks, status = task_controller.list_tasks()
    return jsonify([task_list_view(task) for task in tasks]), status


@task_bp.route('/tasks/<int:task_id>', methods=['GET'])
def get_task(task_id):
    task, status = task_controller.get_task(task_id)
    return jsonify(task_detail_view(task)), status


@task_bp.route('/tasks', methods=['POST'])
def create_task():
    task, status = task_controller.create_task()
    return jsonify(task_view(task)), status


@task_bp.route('/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    task, status = task_controller.update_task(task_id)
    return jsonify(task_view(task)), status


@task_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@admin_required
def delete_task(task_id):
    result, status = task_controller.delete_task(task_id)
    return jsonify(result), status


@task_bp.route('/tasks/search', methods=['GET'])
def search_tasks():
    tasks, status = task_controller.search_tasks()
    return jsonify([task_view(task) for task in tasks]), status


@task_bp.route('/tasks/stats', methods=['GET'])
def task_stats():
    statistics, status = task_controller.task_stats()
    return jsonify(task_stats_view(statistics)), status
