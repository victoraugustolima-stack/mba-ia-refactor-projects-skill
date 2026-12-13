"""Erros do domínio. A tradução para status HTTP fica em middlewares/error_handler.py."""


class ErroAplicacao(Exception):
    def __init__(self, mensagem, **extras):
        super().__init__(mensagem)
        self.corpo = {"erro": mensagem, **extras}


class EntradaInvalida(ErroAplicacao):
    pass


class FormatoNaoSuportado(ErroAplicacao):
    pass


class AcessoNegado(ErroAplicacao):
    pass


class CredenciaisInvalidas(ErroAplicacao):
    pass


class NaoEncontrado(ErroAplicacao):
    pass


class Conflito(ErroAplicacao):
    pass


class BancoIndisponivel(ErroAplicacao):
    def __init__(self):
        super().__init__("Banco de dados indisponível")
        self.corpo = {"status": "erro", "detalhes": "Banco de dados indisponível"}
