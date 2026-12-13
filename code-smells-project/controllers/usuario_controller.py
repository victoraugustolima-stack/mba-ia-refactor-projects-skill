import logging

from flask import jsonify

from controllers.entrada import ler_json, ler_json_preenchido
from models.erros import CredenciaisInvalidas, EntradaInvalida, NaoEncontrado
from views.serializadores import usuario_logado_para_json, usuario_para_json

logger = logging.getLogger(__name__)


class UsuarioController:
    def __init__(self, usuarios):
        self.usuarios = usuarios

    def listar(self):
        usuarios = [usuario_para_json(usuario) for usuario in self.usuarios.listar()]
        return jsonify({"dados": usuarios, "sucesso": True})

    def buscar_por_id(self, usuario_id):
        usuario = self.usuarios.buscar_por_id(usuario_id)
        if not usuario:
            raise NaoEncontrado("Usuário não encontrado")
        return jsonify({"dados": usuario_para_json(usuario), "sucesso": True})

    def criar(self):
        nome, email, senha = _ler_textos(
            ler_json_preenchido(), ("nome", "email", "senha"), "Nome, email e senha"
        )
        usuario_id = self.usuarios.criar(nome, email, senha)
        logger.info("Usuário criado usuario=%s", usuario_id)
        return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201

    def login(self):
        email, senha = _ler_textos(ler_json(), ("email", "senha"), "Email e senha")
        usuario = self.usuarios.autenticar(email, senha)
        if not usuario:
            logger.warning("Login recusado")
            raise CredenciaisInvalidas("Email ou senha inválidos", sucesso=False)
        logger.info("Login aceito usuario=%s", usuario["id"])
        corpo = {"dados": usuario_logado_para_json(usuario), "sucesso": True, "mensagem": "Login OK"}
        return jsonify(corpo)


def _ler_textos(dados, campos, rotulo):
    valores = [dados.get(campo) for campo in campos]
    if not all(valores):
        raise EntradaInvalida(f"{rotulo} são obrigatórios")
    if not all(isinstance(valor, str) for valor in valores):
        raise EntradaInvalida(f"{rotulo} devem ser texto")
    return valores
