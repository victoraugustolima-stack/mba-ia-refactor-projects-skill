"""Proteção das rotas administrativas pelo cabeçalho X-Admin-Token."""
import hmac
from functools import wraps

from flask import request

from models.erros import AcessoNegado

CABECALHO = "X-Admin-Token"


class AutorizacaoAdmin:
    def __init__(self, admin_token):
        self.admin_token = admin_token

    def exigir(self, handler):
        """Nega sempre que o token não confere, inclusive quando não há token configurado."""

        @wraps(handler)
        def protegido(*args, **kwargs):
            if not self.admin_token or not self._token_confere():
                raise AcessoNegado("Acesso negado", sucesso=False)
            return handler(*args, **kwargs)

        return protegido

    def exigir_se_configurado(self, handler):
        """Para leituras que já eram públicas: só protege depois que ADMIN_TOKEN é definido."""
        return self.exigir(handler) if self.admin_token else handler

    def _token_confere(self):
        recebido = request.headers.get(CABECALHO, "")
        return hmac.compare_digest(recebido.encode(), self.admin_token.encode())
