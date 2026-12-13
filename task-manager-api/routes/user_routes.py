from flask import Blueprint, jsonify

from controllers import user_controller
from middlewares.auth import admin_required
from routes.serializers import task_view, user_task_view, user_view

user_bp = Blueprint('users', __name__)


@user_bp.route('/users', methods=['GET'])
def get_users():
    users, status = user_controller.list_users()
    return jsonify([
        {**user_view(user), 'task_count': task_count} for user, task_count in users
    ]), status


@user_bp.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    (user, tasks), status = user_controller.get_user(user_id)
    return jsonify({**user_view(user), 'tasks': [task_view(task) for task in tasks]}), status


@user_bp.route('/users', methods=['POST'])
def create_user():
    user, status = user_controller.create_user()
    return jsonify(user_view(user)), status


@user_bp.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
def update_user(user_id):
    user, status = user_controller.update_user(user_id)
    return jsonify(user_view(user)), status


@user_bp.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_user(user_id):
    result, status = user_controller.delete_user(user_id)
    return jsonify(result), status


@user_bp.route('/users/<int:user_id>/tasks', methods=['GET'])
def get_user_tasks(user_id):
    tasks, status = user_controller.list_user_tasks(user_id)
    return jsonify([user_task_view(task) for task in tasks]), status


@user_bp.route('/login', methods=['POST'])
def login():
    (user, token), status = user_controller.login()
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user_view(user),
        'token': token,
    }), status
