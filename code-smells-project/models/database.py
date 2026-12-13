"""Conexão SQLite por requisição e controle de transação."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from flask import g

INTEIRO_MAXIMO = 2**63 - 1  # maior INTEGER aceito pelo SQLite


class Database:
    def __init__(self, caminho):
        self.caminho = Path(caminho).resolve()

    def abrir(self):
        # isolation_level=None: toda transação é explícita, via transacao().
        conexao = sqlite3.connect(self.caminho, isolation_level=None)
        conexao.row_factory = sqlite3.Row
        return conexao

    def abrir_somente_leitura(self):
        conexao = sqlite3.connect(f"{self.caminho.as_uri()}?mode=ro", uri=True)
        conexao.row_factory = sqlite3.Row
        return conexao

    def conexao(self):
        if "conexao" not in g:
            g.conexao = self.abrir()
            g.conexao.execute("PRAGMA foreign_keys = ON")
        return g.conexao

    def fechar(self, _erro=None):
        conexao = g.pop("conexao", None)
        if conexao is not None:
            conexao.close()

    def executar(self, sql, parametros=()):
        return self.conexao().execute(sql, parametros)

    @contextmanager
    def transacao(self):
        with transacao(self.conexao()) as conexao:
            yield conexao


@contextmanager
def transacao(conexao):
    """Confirma no sucesso e desfaz em qualquer exceção. O IMMEDIATE já reserva a escrita."""
    conexao.execute("BEGIN IMMEDIATE")
    try:
        yield conexao
        conexao.execute("COMMIT")
    except BaseException:
        if conexao.in_transaction:
            conexao.execute("ROLLBACK")
        raise
