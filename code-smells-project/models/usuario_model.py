from werkzeug.security import check_password_hash, generate_password_hash

from models.database import INTEIRO_MAXIMO
from models.erros import Conflito

# A senha fica de fora: só autenticar() a lê, e nunca a devolve.
CAMPOS = "id, nome, email, tipo, criado_em"


class UsuarioModel:
    def __init__(self, database):
        self.database = database

    def listar(self):
        linhas = self.database.executar(f"SELECT {CAMPOS} FROM usuarios ORDER BY id")
        return [dict(linha) for linha in linhas]

    def buscar_por_id(self, usuario_id):
        if usuario_id > INTEIRO_MAXIMO:
            return None
        linha = self.database.executar(
            f"SELECT {CAMPOS} FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()
        return dict(linha) if linha else None

    def criar(self, nome, email, senha):
        senha_hash = generate_password_hash(senha)
        with self.database.transacao() as conexao:
            # Bancos migrados podem não ter o índice único, por isso a checagem explícita.
            if conexao.execute("SELECT 1 FROM usuarios WHERE email = ?", (email,)).fetchone():
                raise Conflito("Email já cadastrado")
            return conexao.execute(
                "INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)", (nome, email, senha_hash)
            ).lastrowid

    def autenticar(self, email, senha):
        # Bancos migrados podem ter emails repetidos: vale a primeira conta com a senha certa.
        linhas = self.database.executar(
            f"SELECT {CAMPOS}, senha FROM usuarios WHERE email = ? ORDER BY id", (email,)
        ).fetchall()
        for linha in linhas:
            if linha["senha"] and check_password_hash(linha["senha"], senha):
                usuario = dict(linha)
                del usuario["senha"]
                return usuario
        return None
