import logging

from flask import jsonify

from config.settings import VERSAO_API
from controllers.entrada import ler_json
from models.erros import EntradaInvalida

logger = logging.getLogger(__name__)


class SistemaController:
    def __init__(self, admin, ambiente):
        self.admin = admin
        self.ambiente = ambiente

    def index(self):
        return jsonify({
            "mensagem": "Bem-vindo à API da Loja",
            "versao": VERSAO_API,
            "endpoints": {
                "produtos": "/produtos",
                "usuarios": "/usuarios",
                "pedidos": "/pedidos",
                "login": "/login",
                "relatorios": "/relatorios/vendas",
                "health": "/health",
            },
        })

    def health(self):
        return jsonify({
            "status": "ok",
            "database": "connected",
            "counts": self.admin.contagens(),
            "versao": VERSAO_API,
            "ambiente": self.ambiente,
        })

    def resetar_banco(self):
        self.admin.apagar_tudo()
        logger.warning("Banco de dados resetado")
        return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True})

    def executar_query(self):
        sql = ler_json().get("sql")
        if not sql:
            raise EntradaInvalida("Query não informada")
        if not isinstance(sql, str):
            raise EntradaInvalida("Query deve ser texto")
        return jsonify({"dados": self.admin.consultar(sql), "sucesso": True})
