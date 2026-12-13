"""Leitura e validação do formato da entrada, comum a todos os controllers."""
import math

from flask import request
from werkzeug.exceptions import BadRequest, UnsupportedMediaType

from models.database import INTEIRO_MAXIMO
from models.erros import EntradaInvalida, FormatoNaoSuportado


def ler_json():
    """Devolve o objeto JSON do body, que pode estar vazio."""
    try:
        dados = request.get_json()
    except UnsupportedMediaType as erro:
        raise FormatoNaoSuportado("Envie o body como application/json") from erro
    except BadRequest as erro:
        raise EntradaInvalida("Dados inválidos") from erro
    if not isinstance(dados, dict):
        raise EntradaInvalida("Dados inválidos")
    return dados


def ler_json_preenchido():
    dados = ler_json()
    if not dados:
        raise EntradaInvalida("Dados inválidos")
    return dados


def ler_filtro_numerico(nome):
    texto = request.args.get(nome)
    if not texto:
        return None
    try:
        valor = float(texto)
    except ValueError as erro:
        raise EntradaInvalida(f"{nome} deve ser um número") from erro
    if not math.isfinite(valor):
        raise EntradaInvalida(f"{nome} deve ser um número")
    return valor


def converter_id(valor, mensagem):
    """Aceita inteiro ou texto numérico, como a API sempre aceitou."""
    if isinstance(valor, str) and valor.isascii() and valor.isdigit() and len(valor) <= 19:
        valor = int(valor)
    if not eh_inteiro(valor):
        raise EntradaInvalida(mensagem)
    return valor


def eh_inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool) and abs(valor) <= INTEIRO_MAXIMO
