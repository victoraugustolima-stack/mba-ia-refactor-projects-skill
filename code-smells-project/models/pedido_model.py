from models.database import INTEIRO_MAXIMO
from models.erros import EntradaInvalida, NaoEncontrado

STATUS_PENDENTE = "pendente"
STATUS_APROVADO = "aprovado"
STATUS_ENVIADO = "enviado"
STATUS_ENTREGUE = "entregue"
STATUS_CANCELADO = "cancelado"
STATUS_VALIDOS = (STATUS_PENDENTE, STATUS_APROVADO, STATUS_ENVIADO, STATUS_ENTREGUE, STATUS_CANCELADO)

PRODUTO_AUSENTE = "Desconhecido"

CONSULTA_PEDIDOS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.id AS produto_existente, pr.nome AS produto_nome
      FROM pedidos p
      LEFT JOIN itens_pedido i ON i.pedido_id = p.id
      LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


class PedidoModel:
    def __init__(self, database):
        self.database = database

    def listar(self):
        return _agrupar(self.database.executar(f"{CONSULTA_PEDIDOS} ORDER BY p.id, i.id"))

    def listar_por_usuario(self, usuario_id):
        if usuario_id > INTEIRO_MAXIMO:
            return []
        return _agrupar(
            self.database.executar(
                f"{CONSULTA_PEDIDOS} WHERE p.usuario_id = ? ORDER BY p.id, i.id", (usuario_id,)
            )
        )

    def criar(self, usuario_id, itens):
        """Grava pedido e itens e baixa o estoque: ou tudo acontece, ou nada."""
        with self.database.transacao() as conexao:
            if not conexao.execute("SELECT 1 FROM usuarios WHERE id = ?", (usuario_id,)).fetchone():
                raise EntradaInvalida("Usuário não encontrado", sucesso=False)

            pedido_id = conexao.execute(
                "INSERT INTO pedidos (usuario_id, status) VALUES (?, ?)", (usuario_id, STATUS_PENDENTE)
            ).lastrowid
            total = 0
            for item in itens:
                total += _adicionar_item(conexao, pedido_id, item["produto_id"], item["quantidade"])
            conexao.execute("UPDATE pedidos SET total = ? WHERE id = ?", (total, pedido_id))
        return {"pedido_id": pedido_id, "total": total}

    def atualizar_status(self, pedido_id, status):
        if status not in STATUS_VALIDOS:
            raise EntradaInvalida("Status inválido")
        if pedido_id > INTEIRO_MAXIMO or not self._gravar_status(pedido_id, status):
            raise NaoEncontrado("Pedido não encontrado")

    def _gravar_status(self, pedido_id, status):
        cursor = self.database.executar(
            "UPDATE pedidos SET status = ? WHERE id = ?", (status, pedido_id)
        )
        return cursor.rowcount > 0


def _adicionar_item(conexao, pedido_id, produto_id, quantidade):
    produto = conexao.execute(
        "SELECT nome, preco FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)
    ).fetchone()
    if produto is None:
        raise EntradaInvalida(f"Produto {produto_id} não encontrado", sucesso=False)

    # A condição no UPDATE impede estoque negativo, inclusive com produto repetido no pedido.
    baixa = conexao.execute(
        "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
        (quantidade, produto_id, quantidade),
    )
    if baixa.rowcount == 0:
        raise EntradaInvalida(f"Estoque insuficiente para {produto['nome']}", sucesso=False)

    conexao.execute(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
        (pedido_id, produto_id, quantidade, produto["preco"]),
    )
    return produto["preco"] * quantidade


def _agrupar(linhas):
    pedidos = {}
    for linha in linhas:
        pedido = pedidos.setdefault(
            linha["id"],
            {
                "id": linha["id"],
                "usuario_id": linha["usuario_id"],
                "status": linha["status"],
                "total": linha["total"],
                "criado_em": linha["criado_em"],
                "itens": [],
            },
        )
        if linha["item_id"] is not None:
            existe = linha["produto_existente"] is not None
            pedido["itens"].append(
                {
                    "produto_id": linha["produto_id"],
                    "produto_nome": linha["produto_nome"] if existe else PRODUTO_AUSENTE,
                    "quantidade": linha["quantidade"],
                    "preco_unitario": linha["preco_unitario"],
                }
            )
    return list(pedidos.values())
