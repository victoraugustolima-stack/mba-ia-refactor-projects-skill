"""Composition root: cria as dependências, registra rotas e sobe o servidor."""
import logging

from flask import Flask
from flask_cors import CORS

from config.settings import Settings
from controllers.pedido_controller import PedidoController
from controllers.produto_controller import ProdutoController
from controllers.relatorio_controller import RelatorioController
from controllers.sistema_controller import SistemaController
from controllers.usuario_controller import UsuarioController
from middlewares.auth import AutorizacaoAdmin
from middlewares.error_handler import registrar_tratamento_de_erros
from models.admin_model import AdminModel
from models.database import Database
from models.pedido_model import PedidoModel
from models.produto_model import ProdutoModel
from models.relatorio_model import RelatorioModel
from models.schema import inicializar
from models.usuario_model import UsuarioModel
from services.notificacao_service import NotificacaoService
from views.pedido_routes import criar_rotas_pedido
from views.produto_routes import criar_rotas_produto
from views.relatorio_routes import criar_rotas_relatorio
from views.sistema_routes import criar_rotas_sistema
from views.usuario_routes import criar_rotas_usuario

logger = logging.getLogger(__name__)


def create_app(settings=None):
    settings = settings or Settings()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    _avisar_configuracao_ausente(settings)

    app = Flask(__name__)
    app.config["SECRET_KEY"] = settings.secret_key
    CORS(app, origins=settings.cors_origins)

    database = Database(settings.database_path)
    inicializar(database)
    app.teardown_appcontext(database.fechar)

    autorizacao = AutorizacaoAdmin(settings.admin_token)
    produtos = ProdutoController(ProdutoModel(database))
    usuarios = UsuarioController(UsuarioModel(database))
    pedidos = PedidoController(PedidoModel(database), NotificacaoService())
    relatorios = RelatorioController(RelatorioModel(database))
    sistema = SistemaController(AdminModel(database), settings.ambiente)

    app.register_blueprint(criar_rotas_produto(produtos))
    app.register_blueprint(criar_rotas_usuario(usuarios, autorizacao))
    app.register_blueprint(criar_rotas_pedido(pedidos, autorizacao))
    app.register_blueprint(criar_rotas_relatorio(relatorios, autorizacao))
    app.register_blueprint(criar_rotas_sistema(sistema, autorizacao))
    registrar_tratamento_de_erros(app)
    return app


def _avisar_configuracao_ausente(settings):
    if not settings.secret_key_definida:
        logger.warning("SECRET_KEY não definida: usando chave aleatória, válida só neste processo")
    if not settings.admin_token:
        logger.warning(
            "ADMIN_TOKEN não definido: rotas /admin bloqueadas e leituras administrativas "
            "(/usuarios, /pedidos, /relatorios/vendas) abertas"
        )


if __name__ == "__main__":
    configuracao = Settings()
    create_app(configuracao).run(
        host=configuracao.host, port=configuracao.port, debug=configuracao.debug
    )
