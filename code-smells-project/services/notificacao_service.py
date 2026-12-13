"""Notificações de pedido. O envio é simulado: cada canal apenas registra no log."""
import logging

from models.pedido_model import STATUS_APROVADO, STATUS_CANCELADO

logger = logging.getLogger(__name__)


class NotificacaoService:
    def pedido_criado(self, pedido_id, usuario_id):
        logger.info("Email simulado: pedido criado pedido=%s usuario=%s", pedido_id, usuario_id)
        logger.info("SMS simulado: pedido recebido pedido=%s", pedido_id)
        logger.info("Push simulado: novo pedido pedido=%s", pedido_id)

    def status_alterado(self, pedido_id, status):
        if status == STATUS_APROVADO:
            logger.info("Pedido aprovado, preparar envio pedido=%s", pedido_id)
        elif status == STATUS_CANCELADO:
            logger.info("Pedido cancelado, devolver estoque manualmente pedido=%s", pedido_id)
