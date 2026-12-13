```
================================
ARCHITECTURE AUDIT REPORT
================================
```

Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, SQLite)
Files:   15 analyzed | 1158 lines of code
Date:    2026-12-13

## Summary
CRITICAL: 4 | HIGH: 4 | MEDIUM: 9 | LOW: 5

## Findings

### 1. [CRITICAL] Credenciais e segredos hardcoded (AP-02)
File: app.py:13, services/notification_service.py:9-10
Description: `SECRET_KEY` está literal no código (`supe…`), assim como a conta de SMTP em `email_user` e `email_password` (`senh…`) no construtor de `NotificationService`. `python-dotenv` está declarado, mas nunca é usado.
Impact: quem lê o repositório obtém a chave com que o Flask assina dados e a credencial da conta de email. Trocar qualquer uma exige alterar código e publicar de novo. Assim que o token for assinado (achado 5), essa chave permitiria forjar login de qualquer usuário.
Recommendation: T-01. Criar `config/settings.py` lendo o ambiente, falhar cedo em produção sem `SECRET_KEY` e adicionar `.env.example`. Os valores atuais devem ser considerados vazados e trocados.

### 2. [CRITICAL] Senha com hash fraco (AP-04)
File: models/user.py:27-32
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()`, sem salt, e `check_password` compara com `==`.
Impact: MD5 sem salt é revertido por tabela pronta em segundos, e usuários com a mesma senha têm o mesmo hash. Como a API devolve esse hash (achado 3), a senha original fica ao alcance de qualquer cliente.
Recommendation: T-04. Usar `generate_password_hash`/`check_password_hash` do Werkzeug. O banco é persistente: reconhecer o MD5 legado e regravar com o novo hash no primeiro login bem-sucedido.

### 3. [CRITICAL] Exposição do hash de senha nas respostas (AP-05)
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui `password`, e quatro endpoints devolvem esse dicionário: `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`.
Impact: `GET /users/1`, sem login, devolve o MD5 da senha do administrador. Iterando os ids, obtêm-se os hashes de todos os usuários.
Recommendation: T-05. Serializar usuário por lista de campos permitidos, sem `password`.

### 4. [CRITICAL] Operações destrutivas e administrativas sem proteção (AP-06)
File: routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/task_routes.py:225-238, routes/report_routes.py:211-223, routes/report_routes.py:12-101, routes/report_routes.py:103-155
Description: nenhuma rota verifica identidade. `update_user` aceita `password`, `role` e `active` de qualquer usuário; `delete_user` apaga o usuário e todas as suas tasks; `delete_task` e `delete_category` também são livres, e os relatórios gerenciais são públicos.
Impact: um `PUT /users/1` anônimo com `{"password": "..."}` toma a conta do administrador, e um `DELETE /users/<id>` elimina em definitivo o histórico de tasks da pessoa.
Recommendation: T-06. Criar `middlewares/auth.py` com verificação de `ADMIN_TOKEN`, ativa quando a variável estiver definida, e aviso no boot quando não estiver, para não quebrar os clientes atuais. Exigir login de usuário comum é decisão de produto e irá para Pending.

### 5. [HIGH] Autenticação falsa e papel escolhido pelo cliente (AP-07)
File: routes/user_routes.py:210, routes/user_routes.py:52, routes/user_routes.py:71-78, routes/user_routes.py:119-122
Description: `login` devolve `'fake-jwt-token-' + str(user.id)`, sem assinatura nem expiração, e nenhuma rota o verifica. `create_user` e `update_user` aceitam `role` do body, inclusive `admin`.
Impact: o token de qualquer usuário é adivinhável pelo id. Qualquer cliente se cadastra como `admin`; hoje isso não concede acesso extra só porque nada é verificado.
Recommendation: T-07. Emitir token assinado e com expiração via `itsdangerous`, mantendo a chave `token`. Submeter a atribuição de papel diferente de `user` à proteção do achado 4.

### 6. [HIGH] Regra de negócio e acesso a dados nas rotas (AP-08)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:240-271, routes/task_routes.py:273-299, routes/user_routes.py:42-90, routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/user_routes.py:153-183, routes/user_routes.py:185-211, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/report_routes.py:157-223
Description: não existe camada de controller. Os handlers validam, consultam o ORM, decidem regra, controlam transação e montam o JSON. `summary_report` tem 90 linhas e calcula atraso, produtividade e atividade recente; `create_task` e `update_task` têm cerca de 70 cada.
Impact: regras como "task atrasada" ou "taxa de conclusão" só podem ser testadas por requisição HTTP com banco, e cada mudança precisa ser repetida em várias rotas.
Recommendation: T-08. Criar `controllers/` por domínio, levar consultas e regras para `models/` e deixar em `routes/` só o mapeamento e a serialização.

### 7. [HIGH] Configuração insegura de execução (AP-19)
File: app.py:34, app.py:15, app.py:11
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` está fixo no código, `CORS(app)` libera qualquer origem e a URI do banco é literal. Severidade elevada de MEDIUM para HIGH pela combinação de `debug=True` com `0.0.0.0`.
Impact: o debugger do Werkzeug fica acessível pela rede, com stack traces em cada erro e um console que permite executar código no servidor. Qualquer site pode chamar a API a partir do navegador de um usuário.
Recommendation: T-01. Ler debug, host, porta, origens de CORS e URI do ambiente, com debug desligado e host `127.0.0.1` por padrão.

### 8. [HIGH] Aplicação global com efeito colateral no import (AP-10)
File: app.py:9-31, seed.py:2
Description: `app` é criado e configurado no nível do módulo, e `db.create_all()` roda no import (linhas 30-31). `seed.py` importa esse módulo e, com isso, abre o banco configurado.
Impact: não há como subir a aplicação com outra configuração. Importar `app` em um teste cria ou acessa o `tasks.db` real.
Recommendation: T-09. Criar a factory `create_app(config)`, mantendo `python seed.py` e `python app.py` funcionando.

### 9. [MEDIUM] Queries N+1 (AP-13)
File: routes/task_routes.py:16-57, routes/user_routes.py:14-24, routes/report_routes.py:55-68, routes/report_routes.py:161-164
Description: `get_tasks` busca usuário e categoria de cada task dentro do laço; `get_users` acessa `len(u.tasks)`, relacionamento lazy; `summary_report` consulta as tasks de cada usuário; `get_categories` faz um `count()` por categoria.
Impact: com o seed, `GET /tasks` executa 17 consultas para 10 tasks, `GET /users` 4 para 3 usuários e `GET /categories` 5 para 4 categorias (medido em cópia temporária). O número cresce com os dados.
Recommendation: T-12. Usar `joinedload` em `Task.user` e `Task.category` e contagens com `GROUP BY`.

### 10. [MEDIUM] Agregação em memória e um COUNT por valor (AP-20)
File: routes/task_routes.py:275-287, routes/report_routes.py:19-43, routes/report_routes.py:109-135
Description: `task_stats` e `summary_report` fazem um `count()` para cada status, e o segundo também para cada prioridade (`p1` a `p5`). Os dois carregam a tabela inteira para contar atrasadas, e `user_report` conta tudo em Python.
Impact: `GET /reports/summary` executa 19 consultas com apenas 10 tasks e 3 usuários, e o uso de memória acompanha o tamanho da tabela.
Recommendation: T-12. Agregar no banco com `GROUP BY` e filtrar atrasadas no `WHERE`.

### 11. [MEDIUM] Código duplicado (AP-14)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:33-37, routes/report_routes.py:132-135, models/task.py:50-60, routes/task_routes.py:17-28, routes/user_routes.py:162-169, routes/task_routes.py:110, routes/task_routes.py:177, models/task.py:39, utils/helpers.py:75, utils/helpers.py:110, routes/user_routes.py:71, routes/user_routes.py:120, utils/helpers.py:111, routes/user_routes.py:61, routes/user_routes.py:106, utils/helpers.py:21
Description: a regra de atraso foi escrita seis vezes nas rotas, embora `Task.is_overdue()` exista e não seja chamada. A serialização de task repete `to_dict()`, a lista de status aparece em cinco lugares, a de papéis em três e a regex de email em três. `create_task` e `update_task` repetem quase toda a validação.
Impact: as cópias já divergem: a data inválida devolve mensagens diferentes na criação e na edição, assim como a senha curta. Um novo status exigiria editar cinco pontos.
Recommendation: T-13. Manter uma única fonte para atraso, serialização, constantes e validação, preservando as mensagens atuais de cada endpoint.

### 12. [MEDIUM] Validação de entrada incompleta (AP-15)
File: routes/task_routes.py:96-99, routes/task_routes.py:113, routes/task_routes.py:140-144, routes/task_routes.py:167-169, routes/task_routes.py:182, routes/task_routes.py:209-213, routes/task_routes.py:261, routes/task_routes.py:264, routes/user_routes.py:61-64, routes/user_routes.py:102-103, routes/user_routes.py:106, routes/user_routes.py:115, routes/user_routes.py:124-125, routes/user_routes.py:201, routes/report_routes.py:177-180, routes/report_routes.py:196-202
Description: os tipos não são verificados antes de `len()`, comparações, regex e `int()`. `update_category` não checa body nulo nem nome vazio, e `color` aceita qualquer texto, mesmo com a coluna definida como `String(7)`.
Impact: confirmado em execução: `GET /tasks/search?priority=abc`, `POST /tasks` com `"priority": "1"`, `PUT /tasks/1` com `"title": null` e `POST /login` com senha numérica respondem 500 em vez de 400. Já `"priority": 2.5`, cor `"azul-claro-demais"` e categoria com nome vazio são gravados com sucesso.
Recommendation: T-14. Validar tipo, presença e faixa na borda, com as mesmas regras em POST e PUT, respondendo 400 em JSON.

### 13. [MEDIUM] Tratamento de erro repetido e genérico (AP-16)
File: routes/task_routes.py:62, routes/task_routes.py:137, routes/task_routes.py:151, routes/task_routes.py:204, routes/task_routes.py:221, routes/task_routes.py:236, routes/user_routes.py:87, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88, app.py:9-31
Description: cada escrita repete `try/commit/except/rollback`, quase sempre com `except:` sem tipo. Não há `errorhandler` registrado em `app.py`.
Impact: `GET /tasks` engole qualquer falha sem registrar a causa. Erros fora dos blocos (achado 12) e rotas inexistentes devolvem HTML em uma API JSON.
Recommendation: T-15. Criar exceções de domínio e `middlewares/error_handler.py`, com log da exceção e resposta JSON genérica.

### 14. [MEDIUM] Integridade referencial ignorada (AP-17)
File: app.py:11, models/task.py:13-14, routes/task_routes.py:116-124, routes/task_routes.py:186-198, models/category.py:8
Description: as chaves estrangeiras são declaradas, mas o SQLite só as aplica com `PRAGMA foreign_keys = ON`, que nunca é executado. A checagem `if user_id:` ignora o valor 0, e `Category.name` não é `UNIQUE` nem verificado.
Impact: `POST /tasks` com `"user_id": 0` responde 201 e grava uma task ligada a um usuário inexistente (confirmado). Também é possível criar duas categorias "Backend", o que divide as contagens.
Recommendation: T-10. Ativar o PRAGMA em cada conexão e validar o id sempre que não for nulo. A unicidade de categoria muda regra e schema em banco existente: irá para Pending.

### 15. [MEDIUM] APIs deprecated e legadas (AP-18)
File: models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:133, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-67, seed.py:69-70, seed.py:74, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:227, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/report_routes.py:105, routes/report_routes.py:192, routes/report_routes.py:213
Description: o projeto usa `datetime.utcnow()` em models, rotas, service, helper e seed, e `Model.query.get()` em 16 pontos das rotas. As demais consultas usam a interface legada `Model.query` (detalhes na tabela abaixo).
Impact: a execução com avisos ativos emitiu `DeprecationWarning` para `utcnow()` e `LegacyAPIWarning` para `Query.get()`. Uma futura versão do Python sem `utcnow()` quebraria a criação de registros e todos os cálculos de atraso.
Recommendation: T-16. Criar um helper `utcnow()` baseado em `datetime.now(timezone.utc)` sem tzinfo, para manter o formato gravado, e migrar para `db.session.get` e `select()`.

### 16. [MEDIUM] Arquivo de rotas com domínios sem relação (AP-03)
File: routes/report_routes.py:157-223
Description: o CRUD de categorias está dentro de `report_routes.py`, registrado no blueprint `reports`. Severidade reduzida de CRITICAL para MEDIUM: são quatro handlers curtos, e a separação não exige redesenho.
Impact: quem procura categorias não as encontra pelo nome do arquivo, e mudanças em relatórios e em categorias disputam o mesmo módulo.
Recommendation: T-03. Extrair `routes/category_routes.py` e o controller correspondente, mantendo os paths.

### 17. [MEDIUM] Listagens sem paginação nem limite (fora do catálogo)
File: routes/task_routes.py:14, routes/task_routes.py:266, routes/user_routes.py:12, routes/user_routes.py:35, routes/user_routes.py:159, routes/report_routes.py:159
Description: todas as listagens executam `.all()` e devolvem a tabela ou o resultado completo.
Impact: `GET /tasks` cresce sem teto em tempo, memória e tamanho de resposta. Somado ao achado 9, é o primeiro endpoint a degradar.
Recommendation: aceitar `limit` e `offset` opcionais nas listagens principais, sem mudar a resposta quando ausentes.

### 18. [LOW] Magic numbers e strings (AP-21)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:104, routes/task_routes.py:113, routes/task_routes.py:167, routes/task_routes.py:169, routes/task_routes.py:182, routes/user_routes.py:64, routes/user_routes.py:115, routes/report_routes.py:24-28, routes/report_routes.py:45, routes/report_routes.py:129, routes/report_routes.py:180, models/category.py:10
Description: limites de título (3 e 200), faixa de prioridade (1 a 5), tamanho de senha (4), janela de 7 dias, corte de alta prioridade (2) e cor padrão estão literais na lógica. Parte deles já existe como constante em `utils/helpers.py:110-116`, sem uso.
Impact: alterar um limite exige procurar cada literal, e o significado de `t.priority <= 2` não aparece no código.
Recommendation: T-17. Definir as constantes junto ao model de cada domínio e usá-las em toda parte.

### 19. [LOW] Nomes ruins ou inconsistentes (AP-22)
File: routes/task_routes.py:16, routes/task_routes.py:51, routes/task_routes.py:283, routes/user_routes.py:14, routes/user_routes.py:37, routes/report_routes.py:24-28, routes/report_routes.py:55, routes/report_routes.py:161, routes/report_routes.py:191-192, models/task.py:45, models/user.py:27
Description: há variáveis como `t`, `u`, `c`, `p`, `p1` a `p5` e `pwd`, e `cat`/`cat_id` convivem com `category_id` e `task_id`.
Impact: a leitura fica mais lenta nos handlers longos, onde `t` percorre laços diferentes dentro da mesma função (`summary_report`).
Recommendation: T-17. Usar `task`, `user`, `category` e `category_id`.

### 20. [LOW] Código morto e imports sem uso (AP-23)
File: services/notification_service.py:1-48, utils/helpers.py:1-116, models/task.py:38-60, models/user.py:34-38, models/task.py:3, app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, requirements.txt:4-6
Description: `NotificationService` não é importado por ninguém. Nenhuma função ou constante de `utils/helpers.py` é usada: `report_routes.py` importa `format_date` e `calculate_percentage`, mas não as chama. `validate_status`, `validate_priority`, `is_overdue` e `is_admin` também não têm chamadas. Há imports ociosos de `json`, `os`, `sys`, `time`, `math` e `hashlib`, e três dependências sem uso.
Impact: o código sugere que existem notificações e validação centralizada que nunca executam, e as dependências ociosas ampliam a instalação e a superfície de ataque.
Recommendation: T-18. Aproveitar o que elimina duplicação (`is_overdue`, constantes, percentual) e remover o restante. `NotificationService` será removido, pois nenhum fluxo o aciona; `python-dotenv` passa a ser usado na configuração.

### 21. [LOW] Log com print (AP-24)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39, utils/helpers.py:41
Description: eventos e erros saem por `print`, sem nível nem stack trace. A linha 83 de `user_routes.py` registra o nome do usuário.
Impact: em produção não dá para filtrar erros nem achar a origem de uma falha, e dados pessoais vão para a saída padrão.
Recommendation: T-18. Usar `logging` com nível configurável, registrando apenas identificadores.

### 22. [LOW] Dependências diretas não declaradas com versão (fora do catálogo)
File: requirements.txt:1-6
Description: o código depende diretamente da API do SQLAlchemy, mas o manifesto fixa só o `flask-sqlalchemy`. SQLAlchemy e Werkzeug ficam livres, e a versão do Python também não é declarada.
Impact: instalações em datas diferentes produzem ambientes diferentes. O ambiente usado na verificação resolveu SQLAlchemy 2.1.10, versão que nenhum arquivo do projeto menciona.
Recommendation: declarar em `requirements.txt` as versões de SQLAlchemy e Werkzeug validadas na Fase 3 e informar a versão do Python no README.

## Deprecated APIs
| API em uso | Local | Situação | Equivalente moderno |
|---|---|---|---|
| `datetime.utcnow()` | models/task.py:15-16, 52; models/user.py:14; models/category.py:11; routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; services/notification_service.py:35; utils/helpers.py:38; seed.py:66-67, 69-70, 74 | Deprecated desde o Python 3.12, com remoção anunciada (aviso confirmado em execução) | `datetime.now(timezone.utc)` |
| `Model.query.get(id)` | routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | Legada desde o SQLAlchemy 2.0 (`LegacyAPIWarning` confirmado em execução) | `db.session.get(Model, id)` |
| `Model.query` (filter, filter_by, all, count, delete) | routes/task_routes.py:14, 247, 275-279, 281; routes/user_routes.py:12, 35, 67, 109, 140, 159, 197; routes/report_routes.py:15-17, 19-22, 24-28, 30, 46, 48, 53, 56, 109, 159, 163; seed.py:11-13, 94-96 | Legada: funciona sem aviso, mas o fornecedor recomenda a API 2.0 | `db.session.execute(select(...))`, `db.session.scalars(...)` |

Também foram verificadas as APIs removidas ou obsoletas do Flask listadas no catálogo (`before_first_request`, `FLASK_ENV`, `flask.Markup`, `JSONEncoder`, `flask.__version__`) e os módulos `imp`, `distutils` e `pkg_resources`: nenhum uso.

## Proposed Structure
```
task-manager-api/
├── app.py                  composition root: create_app(config) e subida do servidor
├── database.py             instância do SQLAlchemy e ativação das chaves estrangeiras (mantido)
├── seed.py                 carga inicial usando a factory (mantido)
├── config/
│   └── settings.py         única leitura de ambiente
├── models/                 entidades, constantes do domínio, consultas, agregações e transações
│   ├── task.py
│   ├── user.py
│   ├── category.py
│   └── report.py           consultas agregadas dos relatórios
├── controllers/            lê a entrada, valida, orquestra models e escolhe o status
│   ├── task_controller.py
│   ├── user_controller.py
│   ├── category_controller.py
│   └── report_controller.py
├── routes/                 View: mapeia método + path e serializa a resposta
│   ├── task_routes.py
│   ├── user_routes.py
│   ├── category_routes.py
│   ├── report_routes.py
│   └── serializers.py      campos permitidos por entidade, sem senha
├── middlewares/
│   ├── auth.py             token assinado e proteção por ADMIN_TOKEN
│   └── error_handler.py    exceções → JSON, com log
├── utils/                  data UTC, percentual e validações compartilhadas
├── .env.example
├── requirements.txt
└── README.md
```
`services/` deixa de existir: seu único conteúdo é código morto, e não há integração externa ativa.

## Contract Impact
- `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`: o campo `password` sai da resposta, porque expõe o hash (achado 3).
- `POST /login`: `token` mantém a chave, mas o valor passa a ser assinado e com expiração (achado 5).
- Entradas com tipo inválido que hoje respondem 500 passam a responder 400 em JSON (achado 12).
- Valores inválidos hoje aceitos passam a ser recusados: prioridade fracionária, cor fora do formato e nome de categoria vazio com 400; `user_id` ou `category_id` igual a 0 com 404 (achados 12 e 14).
- Erros não tratados e rotas inexistentes passam de HTML para JSON, com o mesmo status (achado 13).
- Com `ADMIN_TOKEN` definido, as operações do achado 4 e a atribuição de papel privilegiado respondem 403 sem o token. Sem a variável, continuam como hoje, com aviso no boot.
- CORS, host e debug passam a depender do ambiente. Por padrão, o servidor escuta em `127.0.0.1`, sem debug (achado 7).

```
================================
Total: 22 findings
================================
```
