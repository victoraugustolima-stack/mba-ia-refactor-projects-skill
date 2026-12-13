"""Campos que cada recurso pode expor. O que não está listado aqui não sai na resposta."""

CAMPOS_PRODUTO = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")
CAMPOS_USUARIO = ("id", "nome", "email", "tipo", "criado_em")
CAMPOS_USUARIO_LOGADO = ("id", "nome", "email", "tipo")


def produto_para_json(produto):
    return _selecionar(produto, CAMPOS_PRODUTO)


def usuario_para_json(usuario):
    return _selecionar(usuario, CAMPOS_USUARIO)


def usuario_logado_para_json(usuario):
    return _selecionar(usuario, CAMPOS_USUARIO_LOGADO)


def _selecionar(registro, campos):
    return {campo: registro[campo] for campo in campos}
