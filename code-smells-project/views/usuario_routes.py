from flask import Blueprint


def criar_rotas_usuario(controller, autorizacao):
    rotas = Blueprint("usuarios", __name__)
    rotas.get("/usuarios")(autorizacao.exigir_se_configurado(controller.listar))
    rotas.get("/usuarios/<int:usuario_id>")(autorizacao.exigir_se_configurado(controller.buscar_por_id))
    rotas.post("/usuarios")(controller.criar)
    rotas.post("/login")(controller.login)
    return rotas
