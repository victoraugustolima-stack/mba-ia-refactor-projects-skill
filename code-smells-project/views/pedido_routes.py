from flask import Blueprint


def criar_rotas_pedido(controller, autorizacao):
    rotas = Blueprint("pedidos", __name__)
    rotas.post("/pedidos")(controller.criar)
    rotas.get("/pedidos")(autorizacao.exigir_se_configurado(controller.listar))
    rotas.get("/pedidos/usuario/<int:usuario_id>")(controller.listar_por_usuario)
    rotas.put("/pedidos/<int:pedido_id>/status")(controller.atualizar_status)
    return rotas
