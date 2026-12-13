# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

Com um servidor WSGI, use a factory: `app:create_app()`.

## Configuração

Tudo é opcional e lido de variáveis de ambiente. A lista completa está em `.env.example`, que serve só de referência: exporte as variáveis antes de subir.

```bash
export ADMIN_TOKEN="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python app.py
```

- `ADMIN_TOKEN`: sem ele, `/admin/reset-db` e `/admin/query` respondem 403. Com ele, essas rotas e também `GET /usuarios`, `GET /usuarios/<id>`, `GET /pedidos` e `GET /relatorios/vendas` exigem o cabeçalho `X-Admin-Token`.
- `/admin/query` aceita uma única instrução `SELECT`.
- `HOST`: o padrão é `127.0.0.1`. Use `0.0.0.0` para expor na rede, sempre com `APP_DEBUG=false`.

## Banco de versões anteriores

Um `loja.db` antigo é migrado no primeiro boot: as senhas em texto puro viram hash e as tabelas de pedidos ganham chaves estrangeiras. A versão antiga da aplicação não autentica usuários em um banco já migrado, então guarde uma cópia se precisar voltar.

## Estrutura

```
app.py          composition root: monta as dependências e sobe o servidor
config/         leitura de ambiente
models/         acesso a dados, transações e regras do domínio
controllers/    lê a entrada, chama os models e escolhe o status
views/          rotas e campos expostos em cada resposta
services/       notificações de pedido (simuladas)
middlewares/    token administrativo e tratamento central de erros
```
