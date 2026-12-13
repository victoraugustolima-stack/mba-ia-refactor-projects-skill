# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

Validado com Node.js 24.

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Configuração

Todas as variáveis são opcionais e estão listadas em `.env.example`.

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | porta HTTP |
| `DATABASE_PATH` | `:memory:` | caminho do arquivo SQLite; em memória, os dados somem a cada restart |
| `LOG_LEVEL` | `info` | `error`, `warn` ou `info` |
| `ADMIN_TOKEN` | vazio | quando definido, o relatório financeiro e a exclusão de usuários exigem o header `X-Admin-Token` |

O projeto não carrega `.env` sozinho. Exporte as variáveis ou rode `node --env-file=.env src/app.js`.

Defina `ADMIN_TOKEN` em qualquer ambiente exposto: sem ele, as duas rotas administrativas ficam abertas.

## Estrutura

```
src/
├── config/        leitura do ambiente
├── models/        conexão, schema, seed e consultas
├── services/      checkout, pagamento e hash de senha
├── controllers/   leitura e validação da entrada, chamada de services e models
├── routes/        método + path e serialização da resposta
├── middlewares/   autorização administrativa, handlers async e erros
├── utils/         logger e erros de domínio
├── createApp.js   monta a aplicação com as dependências
└── app.js         inicializa o banco e sobe o servidor
```
