import logging

from flask import jsonify, request

from controllers.entrada import ler_filtro_numerico, ler_json_preenchido
from models.erros import EntradaInvalida, NaoEncontrado
from models.produto_model import CATEGORIA_PADRAO
from views.serializadores import produto_para_json

logger = logging.getLogger(__name__)


class ProdutoController:
    def __init__(self, produtos):
        self.produtos = produtos

    def listar(self):
        produtos = [produto_para_json(produto) for produto in self.produtos.listar()]
        return jsonify({"dados": produtos, "sucesso": True})

    def buscar(self):
        encontrados = self.produtos.buscar(
            termo=request.args.get("q"),
            categoria=request.args.get("categoria"),
            preco_min=ler_filtro_numerico("preco_min"),
            preco_max=ler_filtro_numerico("preco_max"),
        )
        produtos = [produto_para_json(produto) for produto in encontrados]
        return jsonify({"dados": produtos, "total": len(produtos), "sucesso": True})

    def buscar_por_id(self, produto_id):
        produto = self.produtos.buscar_por_id(produto_id)
        if not produto:
            raise NaoEncontrado("Produto não encontrado", sucesso=False)
        return jsonify({"dados": produto_para_json(produto), "sucesso": True})

    def criar(self):
        produto_id = self.produtos.criar(**_ler_produto())
        logger.info("Produto criado produto=%s", produto_id)
        corpo = {"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}
        return jsonify(corpo), 201

    def atualizar(self, produto_id):
        self._exigir_existente(produto_id)
        self.produtos.atualizar(produto_id, **_ler_produto())
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"})

    def excluir(self, produto_id):
        self._exigir_existente(produto_id)
        self.produtos.excluir(produto_id)
        logger.info("Produto excluído produto=%s", produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"})

    def _exigir_existente(self, produto_id):
        if not self.produtos.buscar_por_id(produto_id):
            raise NaoEncontrado("Produto não encontrado")


def _ler_produto():
    dados = ler_json_preenchido()
    for campo, rotulo in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if campo not in dados:
            raise EntradaInvalida(f"{rotulo} é obrigatório")
    return {
        "nome": dados["nome"],
        "descricao": dados.get("descricao", ""),
        "preco": dados["preco"],
        "estoque": dados["estoque"],
        "categoria": dados.get("categoria", CATEGORIA_PADRAO),
    }
