# Arquitetura alvo: MVC para APIs

## Fluxo e direção das dependências

```
requisição → Route (View) → Controller → Model → banco
                                ↓
                        Service (opcional)
resposta  ← View/serializer ← Controller ← dados do domínio
```

As dependências apontam só para dentro. Model não conhece controller; controller não conhece detalhes
de SQL; nada além de rotas e controllers conhece HTTP.

## Responsabilidades

| Camada | Faz | Não faz |
|---|---|---|
| **Config** | lê ambiente, define padrões seguros, falha cedo se faltar segredo em produção | guardar segredo literal |
| **Model** | entidades, consultas, transações, invariantes do domínio (status válidos, cálculo de total) | ler `request`, montar resposta HTTP, imprimir |
| **View / Routes** | liga método + path ao controller; serializa a saída, sem campos sensíveis | regra de negócio, acesso a banco |
| **Controller** | lê a entrada, chama validação, orquestra models e services, escolhe o status | SQL, cálculo de domínio, `try/except` repetido |
| **Service** (opcional) | integrações externas (email, pagamento) e fluxos que cruzam vários models | conhecer HTTP |
| **Middleware** | preocupações transversais: erros, autorização, log | regra de um domínio específico |
| **Composition root** | cria as dependências, injeta e registra rotas e middlewares; único lugar que sobe o servidor | lógica |

Em API JSON não há template: a **View** é a rota com a serialização da resposta.

## Quando criar um Service

Crie só se houver integração externa ou fluxo que coordene mais de um model. Um service que apenas
repassa chamadas é camada inútil: nesse caso o controller chama o model.

## Estrutura de referência

```
<raiz ou src/>
├── config/        settings — toda leitura de ambiente
├── models/        um arquivo por entidade + conexão/schema
├── controllers/   um arquivo por domínio
├── views|routes/  um arquivo por domínio ou um índice pequeno
├── services/      opcional
├── middlewares/   error_handler, auth
└── app            composition root
```

Adapte nomes e extensões à convenção da linguagem (`produto_model.py`, `userModel.js`,
`UserController.java`). Em frameworks com estrutura própria (Django, Rails, NestJS, Spring), siga a
convenção do framework e aplique as responsabilidades acima dentro dela.

## Adaptação ao ponto de partida

- **Monólito**: crie as pastas e quebre por domínio. O comando de inicialização do README e dos
  scripts deve continuar funcionando: se era `python app.py`, mantenha um `app.py` que sobe a aplicação.
- **Parcialmente em camadas**: mantenha o que está certo. Pastas existentes com nome equivalente
  (`routes/` como View) ficam. Extraia o que está no lugar errado, use ou remova o que está sem uso.
- **Já em MVC**: não reestruture. Corrija só os achados.

Não adicione framework, ORM ou dependência nova se a biblioteca padrão ou uma dependência já presente
resolver. Se for indispensável, declare no manifesto e justifique no resultado.

## Regras de verificação

1. Nenhum acesso a banco fora de `models/` (e dos scripts de seed).
2. Nenhum objeto HTTP (`request`, `res`, `jsonify`) em `models/` ou `services/`.
3. Leitura de ambiente só em `config/`.
4. Importar o módulo da aplicação não abre porta nem grava no banco: há uma factory (`create_app`,
   `createApp`) que recebe a configuração.
5. Toda exceção não tratada passa pelo handler central, vai para o log e devolve mensagem genérica.
6. Nenhum arquivo atende dois domínios sem relação.
7. Sem dependência circular entre camadas.
