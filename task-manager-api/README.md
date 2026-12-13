# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, refatorada para MVC.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` apaga os dados atuais e popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias. Se você já tem um `tasks.db` com dados seus, pule o seed.

Validado com Python 3.14. Se a porta 5000 estiver ocupada (no macOS, pelo AirPlay), use `PORT=5001 python app.py`.

## Configuração

As variáveis são lidas do ambiente ou de um arquivo `.env` (modelo em `.env.example`). Nenhuma é obrigatória em desenvolvimento.

- **`SECRET_KEY`**: obrigatória com `APP_ENV=production`.
- **`ADMIN_TOKEN`**: quando definida, exige o cabeçalho `X-Admin-Token` para excluir tasks, usuários e categorias, alterar usuários, criar usuários `admin` ou `manager` e ler relatórios. Sem ela, essas rotas ficam abertas e o boot emite um aviso.
- **`HOST`**: o padrão é `127.0.0.1`. Use `0.0.0.0` para aceitar conexões de outras máquinas.

## Estrutura

```
app.py          create_app() e subida do servidor
database.py     conexão, chaves estrangeiras e transações
seed.py         dados de exemplo
config/         leitura do ambiente
models/         entidades, consultas e regras de domínio
controllers/    validação da entrada e orquestração
routes/         endpoints e formato das respostas
middlewares/    proteção administrativa, token e tratamento de erros
utils/          exceções, validações comuns e data UTC
```

## Banco criado pela versão anterior

Um `tasks.db` existente continua funcionando sem migração. Senhas gravadas em MD5 são aceitas e regravadas com hash com salt no primeiro login de cada usuário.
