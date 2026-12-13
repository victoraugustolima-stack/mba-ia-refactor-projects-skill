from flask import Blueprint


def criar_rotas_produto(controller):
    rotas = Blueprint("produtos", __name__)
    rotas.get("/produtos")(controller.listar)
    rotas.get("/produtos/busca")(controller.buscar)
    rotas.get("/produtos/<int:produto_id>")(controller.buscar_por_id)
    rotas.post("/produtos")(controller.criar)
    rotas.put("/produtos/<int:produto_id>")(controller.atualizar)
    rotas.delete("/produtos/<int:produto_id>")(controller.excluir)
    return rotas
