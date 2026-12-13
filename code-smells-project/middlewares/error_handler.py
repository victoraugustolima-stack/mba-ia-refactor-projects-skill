import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from models.erros import (
    AcessoNegado,
    BancoIndisponivel,
    Conflito,
    CredenciaisInvalidas,
    EntradaInvalida,
    ErroAplicacao,
    FormatoNaoSuportado,
    NaoEncontrado,
)

logger = logging.getLogger(__name__)

STATUS_POR_ERRO = {
    EntradaInvalida: 400,
    CredenciaisInvalidas: 401,
    AcessoNegado: 403,
    NaoEncontrado: 404,
    Conflito: 409,
    FormatoNaoSuportado: 415,
    BancoIndisponivel: 500,
}


def registrar_tratamento_de_erros(app):
    @app.errorhandler(ErroAplicacao)
    def erro_conhecido(erro):
        status = STATUS_POR_ERRO.get(type(erro), 400)
        if status >= 500:
            logger.error("Falha de infraestrutura", exc_info=erro)
        return jsonify(erro.corpo), status

    @app.errorhandler(HTTPException)
    def erro_http(erro):
        return erro  # preserva as respostas 404 e 405 do Flask

    @app.errorhandler(Exception)
    def erro_inesperado(erro):
        logger.error("Erro não tratado", exc_info=erro)
        return jsonify({"erro": "Erro interno"}), 500
