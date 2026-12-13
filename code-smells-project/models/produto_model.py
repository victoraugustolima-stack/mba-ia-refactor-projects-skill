import math

from models.database import INTEIRO_MAXIMO
from models.erros import EntradaInvalida

CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
CATEGORIA_PADRAO = "geral"
NOME_TAMANHO_MINIMO = 2
NOME_TAMANHO_MAXIMO = 200

CAMPOS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


def validar_produto(nome, descricao, preco, estoque, categoria):
    if not isinstance(nome, str):
        raise EntradaInvalida("Nome deve ser texto")
    if not isinstance(descricao, str):
        raise EntradaInvalida("Descrição deve ser texto")
    if not _eh_numero(preco):
        raise EntradaInvalida("Preço deve ser um número")
    if not isinstance(estoque, int) or isinstance(estoque, bool) or estoque > INTEIRO_MAXIMO:
        raise EntradaInvalida("Estoque deve ser um número inteiro")
    if preco < 0:
        raise EntradaInvalida("Preço não pode ser negativo")
    if estoque < 0:
        raise EntradaInvalida("Estoque não pode ser negativo")
    if len(nome) < NOME_TAMANHO_MINIMO:
        raise EntradaInvalida("Nome muito curto")
    if len(nome) > NOME_TAMANHO_MAXIMO:
        raise EntradaInvalida("Nome muito longo")
    if categoria not in CATEGORIAS_VALIDAS:
        raise EntradaInvalida(f"Categoria inválida. Válidas: {list(CATEGORIAS_VALIDAS)}")


def _eh_numero(valor):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return False
    try:
        return math.isfinite(valor)
    except OverflowError:
        return False


class ProdutoModel:
    """Produto com ativo = 0 foi excluído depois de vendido: só aparece no histórico de pedidos."""

    def __init__(self, database):
        self.database = database

    def listar(self):
        linhas = self.database.executar(f"SELECT {CAMPOS} FROM produtos WHERE ativo = 1 ORDER BY id")
        return [dict(linha) for linha in linhas]

    def buscar_por_id(self, produto_id):
        if produto_id > INTEIRO_MAXIMO:
            return None
        linha = self.database.executar(
            f"SELECT {CAMPOS} FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)
        ).fetchone()
        return dict(linha) if linha else None

    def buscar(self, termo=None, categoria=None, preco_min=None, preco_max=None):
        filtros, parametros = ["ativo = 1"], []
        if termo:
            filtros.append("(nome LIKE ? OR descricao LIKE ?)")
            parametros += [f"%{termo}%", f"%{termo}%"]
        if categoria:
            filtros.append("categoria = ?")
            parametros.append(categoria)
        if preco_min is not None:
            filtros.append("preco >= ?")
            parametros.append(preco_min)
        if preco_max is not None:
            filtros.append("preco <= ?")
            parametros.append(preco_max)
        linhas = self.database.executar(
            f"SELECT {CAMPOS} FROM produtos WHERE {' AND '.join(filtros)} ORDER BY id", parametros
        )
        return [dict(linha) for linha in linhas]

    def criar(self, nome, descricao, preco, estoque, categoria):
        validar_produto(nome, descricao, preco, estoque, categoria)
        return self.database.executar(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, float(preco), estoque, categoria),
        ).lastrowid

    def atualizar(self, produto_id, nome, descricao, preco, estoque, categoria):
        validar_produto(nome, descricao, preco, estoque, categoria)
        self.database.executar(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ?"
            " WHERE id = ?",
            (nome, descricao, float(preco), estoque, categoria, produto_id),
        )

    def excluir(self, produto_id):
        """Apaga o produto ou, se ele já foi vendido, apenas o desativa."""
        with self.database.transacao() as conexao:
            vendido = conexao.execute(
                "SELECT 1 FROM itens_pedido WHERE produto_id = ? LIMIT 1", (produto_id,)
            ).fetchone()
            if vendido:
                conexao.execute("UPDATE produtos SET ativo = 0 WHERE id = ?", (produto_id,))
            else:
                conexao.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
