import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_known_error(error):
        if error.status >= 500:
            logger.error(error.message, exc_info=error)
        return jsonify({'error': error.message}), error.status

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        response = error.get_response()  # preserva status e cabeçalhos (ex.: Allow no 405)
        response.data = app.json.dumps({'error': error.name})
        response.content_type = 'application/json'
        return response

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        logger.error('Erro não tratado', exc_info=error)
        return jsonify({'error': 'Erro interno'}), 500
