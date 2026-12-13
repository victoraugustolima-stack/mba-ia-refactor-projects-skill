from flask import Blueprint


def criar_rotas_relatorio(controller, autorizacao):
    rotas = Blueprint("relatorios", __name__)
    rotas.get("/relatorios/vendas")(autorizacao.exigir_se_configurado(controller.vendas))
    return rotas
