"""Operações administrativas que cruzam todas as tabelas."""
import sqlite3
from contextlib import closing

from models.erros import BancoIndisponivel, EntradaInvalida

TABELAS_FILHAS_PRIMEIRO = ("itens_pedido", "pedidos", "produtos", "usuarios")
ACOES_DE_LEITURA = (
    sqlite3.SQLITE_SELECT,
    sqlite3.SQLITE_READ,
    sqlite3.SQLITE_FUNCTION,
    sqlite3.SQLITE_RECURSIVE,
)


def _autorizar_leitura(acao, tabela, coluna, _banco, _origem):
    if acao == sqlite3.SQLITE_READ and (tabela, coluna) == ("usuarios", "senha"):
        return sqlite3.SQLITE_IGNORE  # a coluna é lida como NULL
    return sqlite3.SQLITE_OK if acao in ACOES_DE_LEITURA else sqlite3.SQLITE_DENY


class AdminModel:
    def __init__(self, database):
        self.database = database

    def contagens(self):
        try:
            linha = self.database.executar(
                """
                SELECT (SELECT COUNT(*) FROM produtos WHERE ativo = 1) AS produtos,
                       (SELECT COUNT(*) FROM usuarios) AS usuarios,
                       (SELECT COUNT(*) FROM pedidos) AS pedidos
                """
            ).fetchone()
        except sqlite3.Error as erro:
            raise BancoIndisponivel() from erro
        return dict(linha)

    def apagar_tudo(self):
        with self.database.transacao() as conexao:
            for tabela in TABELAS_FILHAS_PRIMEIRO:
                conexao.execute(f"DELETE FROM {tabela}")

    def consultar(self, sql):
        """Executa uma única instrução de leitura, em conexão que não consegue escrever."""
        with closing(self.database.abrir_somente_leitura()) as conexao:
            conexao.set_authorizer(_autorizar_leitura)
            try:
                return [dict(linha) for linha in conexao.execute(sql).fetchall()]
            except (sqlite3.Error, sqlite3.Warning, ValueError) as erro:
                raise EntradaInvalida(
                    "Query inválida: envie uma única instrução de leitura (SELECT)"
                ) from erro
