from flask import jsonify

from controllers.entrada import converter_id, eh_inteiro, ler_json, ler_json_preenchido
from models.erros import EntradaInvalida


class PedidoController:
    def __init__(self, pedidos, notificacoes):
        self.pedidos = pedidos
        self.notificacoes = notificacoes

    def listar(self):
        return jsonify({"dados": self.pedidos.listar(), "sucesso": True})

    def listar_por_usuario(self, usuario_id):
        return jsonify({"dados": self.pedidos.listar_por_usuario(usuario_id), "sucesso": True})

    def criar(self):
        usuario_id, itens = _ler_pedido()
        pedido = self.pedidos.criar(usuario_id, itens)
        self.notificacoes.pedido_criado(pedido["pedido_id"], usuario_id)
        corpo = {"dados": pedido, "sucesso": True, "mensagem": "Pedido criado com sucesso"}
        return jsonify(corpo), 201

    def atualizar_status(self, pedido_id):
        status = ler_json().get("status", "")
        self.pedidos.atualizar_status(pedido_id, status)
        self.notificacoes.status_alterado(pedido_id, status)
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"})


def _ler_pedido():
    dados = ler_json_preenchido()
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens")
    if not usuario_id:
        raise EntradaInvalida("Usuario ID é obrigatório")
    if not itens:
        raise EntradaInvalida("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list):
        raise EntradaInvalida("Itens devem ser uma lista")
    return converter_id(usuario_id, "Usuario ID inválido"), [_ler_item(item) for item in itens]


def _ler_item(item):
    if not isinstance(item, dict) or "produto_id" not in item or "quantidade" not in item:
        raise EntradaInvalida("Cada item deve ter produto_id e quantidade")
    quantidade = item["quantidade"]
    if not eh_inteiro(quantidade) or quantidade < 1:
        raise EntradaInvalida("Quantidade deve ser um número inteiro maior que zero")
    return {
        "produto_id": converter_id(item["produto_id"], "Produto ID inválido"),
        "quantidade": quantidade,
    }
