"""Toda leitura de ambiente da aplicação acontece aqui."""
import os
import secrets

VERSAO_API = "1.0.0"


class Settings:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.debug = env.get("APP_DEBUG", "false").lower() == "true"
        self.host = env.get("HOST", "127.0.0.1")
        self.port = int(env.get("PORT", "5000"))
        self.ambiente = env.get("APP_ENV", "producao")
        self.database_path = env.get("DATABASE_PATH", "loja.db")
        self.cors_origins = [
            origem.strip() for origem in env.get("CORS_ORIGINS", "*").split(",") if origem.strip()
        ]
        self.admin_token = env.get("ADMIN_TOKEN", "")
        self.secret_key_definida = bool(env.get("SECRET_KEY"))
        # Sem SECRET_KEY, usa uma chave aleatória que vale só enquanto o processo viver.
        self.secret_key = env.get("SECRET_KEY") or secrets.token_hex(32)
