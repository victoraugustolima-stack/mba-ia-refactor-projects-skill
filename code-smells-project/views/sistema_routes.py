from flask import Blueprint


def criar_rotas_sistema(controller, autorizacao):
    rotas = Blueprint("sistema", __name__)
    rotas.get("/")(controller.index)
    rotas.get("/health")(controller.health)
    rotas.post("/admin/reset-db")(autorizacao.exigir(controller.resetar_banco))
    rotas.post("/admin/query")(autorizacao.exigir(controller.executar_query))
    return rotas
