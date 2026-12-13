"""Única leitura de ambiente da aplicação."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent.parent / '.env'
ONE_HOUR_IN_SECONDS = 3600


class Settings:
    def __init__(self, env):
        self.production = env.get('APP_ENV', 'development') == 'production'
        self.debug = env.get('APP_DEBUG', 'false').lower() == 'true'
        self.host = env.get('HOST') or '127.0.0.1'
        self.port = int(env.get('PORT') or 5000)
        self.log_level = (env.get('LOG_LEVEL') or 'INFO').upper()
        self.database_url = env.get('DATABASE_URL') or 'sqlite:///tasks.db'
        self.cors_origins = [
            origin.strip() for origin in (env.get('CORS_ORIGINS') or '*').split(',')
        ]
        self.admin_token = env.get('ADMIN_TOKEN') or None
        self.token_ttl = int(env.get('TOKEN_TTL_SECONDS') or ONE_HOUR_IN_SECONDS)
        self.secret_key = env.get('SECRET_KEY') or self._development_secret()

    def _development_secret(self):
        if self.production:
            raise RuntimeError('SECRET_KEY é obrigatória em produção')
        return secrets.token_hex(32)


def load_settings():
    load_dotenv(ENV_FILE)
    return Settings(os.environ)
