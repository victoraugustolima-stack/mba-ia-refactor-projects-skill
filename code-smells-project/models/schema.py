"""Criação do schema e migração de bancos gerados pela versão anterior."""
import logging
import sqlite3
from contextlib import closing

from werkzeug.security import generate_password_hash

from models.database import transacao
from models.seed import popular

logger = logging.getLogger(__name__)

VERSAO_SCHEMA = 1

TABELAS = {
    "produtos": """(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    "usuarios": """(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    "pedidos": """(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER REFERENCES usuarios (id),
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""",
    "itens_pedido": """(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER REFERENCES pedidos (id),
        produto_id INTEGER REFERENCES produtos (id),
        quantidade INTEGER,
        preco_unitario REAL
    )""",
}

# Tabelas que a versão anterior criava sem chave estrangeira.
COLUNAS_A_RECRIAR = {
    "pedidos": "id, usuario_id, status, total, criado_em",
    "itens_pedido": "id, pedido_id, produto_id, quantidade, preco_unitario",
}


def inicializar(database):
    with closing(database.abrir()) as conexao:
        # Aqui as chaves estrangeiras ficam desligadas (padrão do SQLite), porque
        # bancos antigos podem ter registros órfãos que a migração precisa preservar.
        with transacao(conexao):
            migrar = _eh_banco_antigo(conexao)
            for tabela, colunas in TABELAS.items():
                conexao.execute(f"CREATE TABLE IF NOT EXISTS {tabela} {colunas}")
            if migrar:
                _migrar_banco_antigo(conexao)
            conexao.execute(f"PRAGMA user_version = {VERSAO_SCHEMA}")
            popular(conexao)
        if migrar:
            # Reescreve o arquivo para não sobrar senha em texto puro em páginas livres.
            conexao.execute("VACUUM")
            logger.info("Banco da versão anterior migrado")
        _garantir_email_unico(conexao)


def _eh_banco_antigo(conexao):
    versao = conexao.execute("PRAGMA user_version").fetchone()[0]
    existe = conexao.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'usuarios'"
    ).fetchone()
    return versao < VERSAO_SCHEMA and existe is not None


def _migrar_banco_antigo(conexao):
    usuarios = conexao.execute("SELECT id, senha FROM usuarios WHERE senha IS NOT NULL").fetchall()
    for usuario in usuarios:
        conexao.execute(
            "UPDATE usuarios SET senha = ? WHERE id = ?",
            (generate_password_hash(str(usuario["senha"])), usuario["id"]),
        )
    for tabela, colunas in COLUNAS_A_RECRIAR.items():
        _recriar_tabela(conexao, tabela, colunas)


def _recriar_tabela(conexao, tabela, colunas):
    sequencia = conexao.execute(
        "SELECT seq FROM sqlite_sequence WHERE name = ?", (tabela,)
    ).fetchone()
    conexao.execute(f"CREATE TABLE {tabela}_nova {TABELAS[tabela]}")
    conexao.execute(f"INSERT INTO {tabela}_nova ({colunas}) SELECT {colunas} FROM {tabela}")
    conexao.execute(f"DROP TABLE {tabela}")
    conexao.execute(f"ALTER TABLE {tabela}_nova RENAME TO {tabela}")
    if sequencia:
        # Mantém a numeração, para não reutilizar o id de um registro já apagado.
        conexao.execute("DELETE FROM sqlite_sequence WHERE name = ?", (tabela,))
        conexao.execute(
            "INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)", (tabela, sequencia["seq"])
        )


def _garantir_email_unico(conexao):
    try:
        conexao.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_usuarios_email ON usuarios (email)")
    except sqlite3.IntegrityError:
        logger.warning(
            "Há emails repetidos em usuarios: índice único não criado. "
            "Novos cadastros repetidos continuam sendo recusados."
        )
