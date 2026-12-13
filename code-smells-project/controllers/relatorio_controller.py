from flask import jsonify


class RelatorioController:
    def __init__(self, relatorios):
        self.relatorios = relatorios

    def vendas(self):
        return jsonify({"dados": self.relatorios.vendas(), "sucesso": True})
