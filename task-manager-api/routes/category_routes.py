from flask import Blueprint, jsonify

from controllers import category_controller
from middlewares.auth import admin_required
from routes.serializers import category_view

category_bp = Blueprint('categories', __name__)


@category_bp.route('/categories', methods=['GET'])
def get_categories():
    categories, status = category_controller.list_categories()
    return jsonify([
        {**category_view(category), 'task_count': task_count}
        for category, task_count in categories
    ]), status


@category_bp.route('/categories', methods=['POST'])
def create_category():
    category, status = category_controller.create_category()
    return jsonify(category_view(category)), status


@category_bp.route('/categories/<int:category_id>', methods=['PUT'])
def update_category(category_id):
    category, status = category_controller.update_category(category_id)
    return jsonify(category_view(category)), status


@category_bp.route('/categories/<int:category_id>', methods=['DELETE'])
@admin_required
def delete_category(category_id):
    result, status = category_controller.delete_category(category_id)
    return jsonify(result), status
