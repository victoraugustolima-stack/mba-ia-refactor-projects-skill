from models.pedido_model import STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE

# (faturamento acima de, taxa), da maior faixa para a menor
FAIXAS_DESCONTO = ((10000, 0.1), (5000, 0.05), (1000, 0.02))


def calcular_desconto(faturamento):
    for minimo, taxa in FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * taxa
    return 0


class RelatorioModel:
    def __init__(self, database):
        self.database = database

    def vendas(self):
        linha = self.database.executar(
            """
            SELECT COUNT(*) AS total_pedidos,
                   COALESCE(SUM(total), 0) AS faturamento,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS pendentes,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS aprovados,
                   COUNT(CASE WHEN status = ? THEN 1 END) AS cancelados
              FROM pedidos
            """,
            (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO),
        ).fetchone()
        total_pedidos, faturamento = linha["total_pedidos"], linha["faturamento"]
        desconto = calcular_desconto(faturamento)
        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": linha["pendentes"],
            "pedidos_aprovados": linha["aprovados"],
            "pedidos_cancelados": linha["cancelados"],
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
