================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | 780 lines of code
Date:    2026-12-13

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 7 | LOW: 4

## Findings

### 1. [CRITICAL] SQL Injection / consulta por concatenação (AP-01)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-297
Description: Toda consulta com parâmetro em `models.py` é montada com `+`. Em `login_usuario`, `criar_usuario`, `criar_produto`, `atualizar_produto`, `buscar_produtos` e `criar_pedido`, o valor vem direto da requisição. Nas rotas com `<int:id>` o valor já chega como inteiro, mas o padrão é o mesmo.
Impact: Em uma cópia do banco, `login_usuario` com email `' OR 1=1 --` e senha qualquer devolveu o usuário Admin. Um `UNION` no termo de `buscar_produtos` devolveu as senhas de todos os usuários. Entradas legítimas também falham: criar o produto "Copo d'agua" gera erro de sintaxe SQL, que a API devolve como 500.
Recommendation: Usar placeholders `?` com parâmetros separados em todas as consultas, inclusive nos filtros dinâmicos da busca (T-02).

### 2. [CRITICAL] Operações destrutivas e execução de SQL sem proteção (AP-06)
File: app.py:47-57, app.py:59-78
Description: `executar_query` executa qualquer texto recebido no campo `sql` e faz `commit` se não for `SELECT`. `reset_database` apaga as quatro tabelas. Nenhuma das duas rotas verifica quem chama.
Impact: Qualquer pessoa com acesso à porta 5000 lê, altera ou apaga o banco inteiro com uma requisição. Como o servidor escuta em `0.0.0.0` com CORS aberto, isso alcança a rede toda.
Recommendation: Manter as rotas, mas exigir um token administrativo vindo do ambiente e negar com 403 por padrão. Em `/admin/query`, usar também conexão somente leitura e uma única instrução (T-06).

### 3. [CRITICAL] Segredo hardcoded (AP-02)
File: app.py:7, controllers.py:289
Description: A `SECRET_KEY` (`minh...`) está literal no código e repetida em `health_check`.
Impact: Quem lê o repositório conhece a chave que assina sessões e tokens do Flask. Trocá-la exige alterar o código em dois lugares.
Recommendation: Ler a chave do ambiente em `config/settings.py`, sem fallback literal, e substituir o valor atual, que já está comprometido (T-01).

### 4. [CRITICAL] Senha em texto puro (AP-04)
File: models.py:109-111, models.py:126-129, database.py:31, database.py:75-83
Description: `criar_usuario` grava a senha como veio da requisição, `login_usuario` a compara dentro do SQL (`senha = '...'`) e o seed insere senhas legíveis.
Impact: Qualquer vazamento do `loja.db`, ou os achados 1, 2 e 5, entrega as senhas prontas para uso, inclusive a do administrador.
Recommendation: Gravar hash com salt via `werkzeug.security`, que já vem com o Flask, comparar fora do SQL e migrar as senhas existentes (T-04).

### 5. [CRITICAL] Exposição de dados sensíveis em respostas e logs (AP-05)
File: models.py:79-86, models.py:95-102, controllers.py:130-132, controllers.py:138-140, controllers.py:285-289, controllers.py:161, controllers.py:179, controllers.py:182
Description: `get_todos_usuarios` e `get_usuario_por_id` incluem `senha` no dicionário que vira JSON. `health_check` devolve `secret_key`, `db_path` e `debug`. Os logs de cadastro e login gravam o email do usuário.
Impact: Um `GET /usuarios` sem login entrega email e senha de todos os clientes e do admin. Um `GET /health` entrega a chave da aplicação.
Recommendation: Serializar por lista de campos permitidos, retirar os campos internos do health check e registrar só o id do usuário nos logs (T-05).

### 6. [CRITICAL] God File e SQL espalhado entre camadas (AP-03)
File: models.py:1-314, app.py:47-78, controllers.py:264-290, database.py:7-86
Description: `models.py` atende produtos, usuários, pedidos e relatórios, misturando SQL, regra (`criar_pedido`, desconto em `relatorio_vendas`) e formatação da resposta. O SQL também aparece em `app.py` (rotas admin) e em `health_check`. `get_db` junta conexão, schema e seed.
Impact: Uma mudança em produtos mexe no mesmo arquivo de login e pedidos. Não há um ponto único de acesso ao banco para corrigir ou testar os outros achados.
Recommendation: Dividir por domínio e camada: um model, um controller e um arquivo de rotas por entidade, com conexão, schema e seed separados (T-03).

### 7. [HIGH] Login sem efeito e dados administrativos abertos (AP-07, AP-06)
File: controllers.py:167-183, app.py:14-16, app.py:18-19, app.py:24-26, app.py:28
Description: `login` confere email e senha, mas não emite token nem sessão, e nenhuma rota verifica identidade ou o campo `tipo`. Leituras administrativas (`/usuarios`, `/pedidos`, `/relatorios/vendas`) e escritas (produtos, status de pedido) estão abertas.
Impact: O papel `admin` não protege nada. Qualquer cliente vê o faturamento e os pedidos dos outros, altera preços e aprova pedidos.
Recommendation: Proteger as leituras administrativas com o token quando ele estiver configurado e avisar no boot quando não estiver (T-06). Exigir login nas rotas abertas quebraria os clientes atuais, portanto é decisão de produto e fica como pendência (T-07).

### 8. [HIGH] Regra de negócio e efeitos colaterais fora do lugar (AP-08)
File: controllers.py:24-62, controllers.py:64-96, controllers.py:188-220, controllers.py:237-255, models.py:256-262
Description: `criar_produto` e `atualizar_produto` têm mais de 30 linhas e carregam as regras de preço, estoque e categoria. `criar_pedido` e `atualizar_status_pedido` decidem dentro do handler quais notificações disparar. A faixa de desconto está embutida na função que consulta o banco.
Impact: As regras de produto e notificação só podem ser testadas por requisição HTTP, e o desconto só com banco populado. Outro ponto de entrada teria de copiar essas regras.
Recommendation: Levar as invariantes para os models, o cálculo de desconto para uma função pura e as notificações para um service (T-08).

### 9. [HIGH] Escrita em várias etapas sem transação (AP-11)
File: models.py:133-169
Description: `criar_pedido` grava o pedido, os itens e a baixa de estoque sem `rollback` em caso de erro. A checagem de estoque (linha 144) é separada da baixa (linhas 163-166), que não tem condição.
Impact: Em teste, uma falha ao gravar o item deixou a transação aberta na conexão compartilhada, e o `commit` da operação seguinte gravou o pedido sem itens. Um pedido com o mesmo produto em duas linhas de 8 unidades passou na checagem e levou o estoque de 8 para -8.
Recommendation: Envolver tudo em uma transação com rollback, somar as quantidades por produto e baixar com `UPDATE ... WHERE estoque >= ?`, conferindo as linhas afetadas (T-10).

### 10. [HIGH] Conexão global compartilhada entre threads (AP-09)
File: database.py:4-11, database.py:86
Description: `db_connection` é uma variável global criada sob demanda e reutilizada por todas as requisições, com `check_same_thread=False` e sem lock.
Impact: O servidor do Flask atende em várias threads. Requisições simultâneas dividem a mesma transação, então o `commit` de uma pode gravar o trabalho incompleto de outra. A criação inicial também pode ocorrer duas vezes.
Recommendation: Usar uma conexão por requisição, guardada em `flask.g` e fechada no teardown (T-09).

### 11. [HIGH] Acoplamento forte, sem injeção de dependência (AP-10)
File: app.py:6-9, database.py:5, models.py:1, models.py:5, controllers.py:2-3, controllers.py:266
Description: Cada função de `models.py` busca a conexão em `get_db()`, e os controllers importam `models` e `database` diretamente. A aplicação é criada no import, sem factory, e o caminho do banco é fixo.
Impact: Não dá para testar com um banco temporário ou outra configuração sem alterar variáveis de módulo. Os testes usariam o `loja.db` real.
Recommendation: Criar `create_app(config)` como composition root, que monta models e controllers recebendo suas dependências (T-09).

### 12. [HIGH] Configuração insegura de execução (AP-19)
File: app.py:8, app.py:9, app.py:88, database.py:5, controllers.py:286, controllers.py:288
Description: `debug=True` está fixo junto com `host="0.0.0.0"`, o CORS aceita qualquer origem e porta, host e banco são literais. O health check informa ambiente "producao" com debug ligado. A severidade subiu de MEDIUM para HIGH pela combinação de debug com `0.0.0.0`.
Impact: O debugger do Werkzeug fica exposto à rede, o que pode permitir execução de código no servidor. Mudar de ambiente exige editar o código.
Recommendation: Ler debug, host, porta, origens de CORS e caminho do banco do ambiente, com debug desligado e host local por padrão (T-01).

### 13. [MEDIUM] Queries N+1 (AP-13)
File: models.py:177-199, models.py:209-231, models.py:139-140, models.py:154-155
Description: `get_pedidos_usuario` e `get_todos_pedidos` fazem uma consulta de itens por pedido e uma de produto por item. `criar_pedido` consulta cada produto duas vezes.
Impact: Listar 100 pedidos com 3 itens executa 401 consultas, e `GET /pedidos` não tem paginação, então o custo cresce com o histórico.
Recommendation: Buscar itens e nomes de produto em uma consulta com `JOIN` e agrupar por pedido (T-12).

### 14. [MEDIUM] Código duplicado (AP-14)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-46, controllers.py:72-90
Description: A conversão de linha em produto aparece três vezes e a de usuário, duas. As duas listagens de pedidos são iguais, exceto pelo `WHERE`. A validação de produto foi copiada entre criação e atualização.
Impact: As cópias já divergiram: a atualização não valida tamanho do nome nem categoria. Um campo novo em produto exige três edições.
Recommendation: Criar uma função de serialização por entidade, uma consulta única de pedidos com filtro opcional e um validador de produto compartilhado (T-13).

### 15. [MEDIUM] Validação de entrada ausente ou incompleta (AP-15)
File: controllers.py:43-50, controllers.py:87-92, controllers.py:118-121, controllers.py:153-160, controllers.py:169-171, controllers.py:195-203, controllers.py:239-245, models.py:294-297, app.py:61-62
Description: Tipos não são conferidos (`preco < 0` com texto, `len(nome)` com número, `float(preco_min)`), e `dados.get` é chamado sem checar se o body existe em `login`, `atualizar_status_pedido` e `executar_query`. `criar_pedido` não valida quantidade, `produto_id` nem a existência do usuário. O PUT de produto aceita nome vazio e categoria inválida. O filtro `preco_max=0` é ignorado.
Impact: Em teste, um pedido do usuário inexistente 999 com quantidade -5 foi aceito, com total de -29999,95 e estoque subindo de 10 para 15. Atualizar o status do pedido inexistente 9999 retornou sucesso. Outras entradas inválidas viram 500 em vez de 400.
Recommendation: Validar presença, tipo e faixa na borda, respondendo 400 para entrada inválida e 404 para pedido inexistente (T-14).

### 16. [MEDIUM] Tratamento de erro repetido e que vaza detalhes (AP-16)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78
Description: Os 16 handlers de `controllers.py` e `executar_query` repetem `except Exception` e devolvem `str(e)` ao cliente. Não há `errorhandler` central.
Impact: O cliente recebe mensagens internas do SQLite, o que facilita explorar o achado 1. Erros HTTP do Flask, como JSON malformado, são capturados e viram 500. A maioria dos erros não vai para o log.
Recommendation: Remover os `try/except` repetidos e registrar um handler central, com log completo e mensagem genérica na resposta (T-15).

### 17. [MEDIUM] Integridade referencial ignorada (AP-17)
File: database.py:30, database.py:36-53, models.py:65-70
Description: `usuario_id`, `pedido_id` e `produto_id` não têm `FOREIGN KEY`, e `email` não é `UNIQUE`. `deletar_produto` apaga o produto mesmo que ele esteja em pedidos.
Impact: Em teste, dois usuários ficaram com o mesmo email, e excluir um produto vendido fez o pedido exibir "Desconhecido". O histórico de vendas perde informação.
Recommendation: Declarar chaves estrangeiras com `PRAGMA foreign_keys = ON`, tornar o email único e desativar (coluna `ativo`, hoje sem uso) em vez de apagar o produto que já tem pedidos (T-10).

### 18. [MEDIUM] Agregação com uma consulta por status (AP-20)
File: models.py:239-254
Description: `relatorio_vendas` executa cinco consultas na mesma tabela: total, soma e uma contagem para cada um de três status.
Impact: São cinco varreduras de `pedidos` por chamada, e os números podem divergir entre si se um pedido entrar no meio. Os status `enviado` e `entregue` não são contados, então as parcelas não fecham com o total.
Recommendation: Usar uma única consulta com agregação condicional ou `GROUP BY status` (T-12).

### 19. [MEDIUM] Cancelamento sem efeito no estoque e no faturamento (fora do catálogo)
File: models.py:242-245, models.py:275-283, controllers.py:247-250
Description: Cancelar um pedido só troca o texto do status. A devolução de estoque existe apenas como mensagem impressa ("Devolver estoque"), e `relatorio_vendas` soma o total dos pedidos cancelados. Qualquer transição é aceita, inclusive de `entregue` para `pendente`.
Impact: Em teste, o estoque não mudou após o cancelamento. O faturamento, o desconto e o ticket médio saem inflados por vendas que não aconteceram.
Recommendation: Isolar a regra de status no model de pedido (T-08). Devolver estoque e excluir cancelados do faturamento muda a regra de negócio, por isso a Fase 3 manterá os números atuais e registrará a pendência, salvo se você pedir a correção na resposta.

### 20. [LOW] Magic numbers e strings (AP-21)
File: models.py:257-262, controllers.py:47-52, controllers.py:242, app.py:36, controllers.py:285
Description: Faixas e percentuais de desconto, limites do nome, categorias, status válidos e a versão "1.0.0" são literais no meio da lógica.
Impact: Mudar uma faixa de desconto ou incluir uma categoria exige procurar o valor dentro das funções. A versão precisa ser alterada em dois arquivos.
Recommendation: Extrair constantes nomeadas junto da entidade correspondente (T-17).

### 21. [LOW] Nomes ruins ou inconsistentes (AP-22)
File: models.py:24, models.py:54, models.py:65, models.py:89, models.py:187, models.py:191, controllers.py:14, controllers.py:56, controllers.py:64, controllers.py:98, controllers.py:136, controllers.py:160
Description: `id` sombreia a função nativa do Python, `cursor2` e `cursor3` não dizem o que percorrem, e `models.py` mistura prefixos `get_` com `buscar_` e `criar_`.
Impact: A leitura fica mais lenta, e é difícil prever o nome de uma função ao procurá-la.
Recommendation: Adotar `produto_id`, `usuario_id` e verbos em português de forma consistente, sem alterar os paths (T-17).

### 22. [LOW] Imports sem uso (AP-23)
File: models.py:2, database.py:2
Description: `sqlite3` em `models.py` e `os` em `database.py` são importados e nunca referenciados, o que foi confirmado por busca.
Impact: Sugerem dependências que não existem, como se `models.py` usasse o driver diretamente.
Recommendation: Remover os imports (T-18).

### 23. [LOW] Log com print (AP-24)
File: app.py:56, app.py:83-86, controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250
Description: Toda a saída operacional usa `print`, inclusive mensagens que simulam envio de email, SMS e push. Os prints que expõem email estão no achado 5.
Impact: Não há nível, horário nem origem. Não é possível filtrar erros nem desligar mensagens em produção.
Recommendation: Usar `logging` com um logger por módulo e configuração única no boot (T-18).

## Deprecated APIs

Nenhuma API deprecated encontrada. Foi verificado:

- **Flask 3.1.1:** nenhum uso de `before_first_request`, `FLASK_ENV`, `flask.Markup`, `JSONEncoder` ou `flask.__version__`. `add_url_rule`, `route`, `get_json` e `jsonify` seguem suportados.
- **Python:** nenhum uso de `datetime.utcnow()`, `utcfromtimestamp()`, `distutils` ou `pkg_resources`; `imp` também não é importado.
- **sqlite3:** `models.py` e `database.py` rodaram em cópia temporária no Python 3.14 com `-W error::DeprecationWarning`, sem avisos.
- **Limite da verificação:** o Flask não está instalado neste ambiente, então `app.py` e `controllers.py` foram verificados só por leitura.

## Proposed Structure

```
code-smells-project/
├── app.py                  composition root: create_app(config) e inicialização (python app.py continua valendo)
├── config/
│   └── settings.py         toda leitura de ambiente, com padrões seguros
├── models/                 acesso a dados, transações e regras do domínio
│   ├── database.py         conexão por requisição e schema
│   ├── seed.py             dados de exemplo
│   ├── produto_model.py
│   ├── usuario_model.py
│   ├── pedido_model.py
│   ├── relatorio_model.py
│   └── admin_model.py      reset, consulta somente leitura e contagens do health
├── controllers/            lê a entrada, valida, orquestra e escolhe o status
│   ├── produto_controller.py
│   ├── usuario_controller.py
│   ├── pedido_controller.py
│   ├── relatorio_controller.py
│   └── sistema_controller.py   index, health e admin
├── views/                  rotas (blueprints) e serialização sem campos sensíveis
│   ├── produto_routes.py
│   ├── usuario_routes.py
│   ├── pedido_routes.py
│   ├── relatorio_routes.py
│   └── sistema_routes.py
├── services/
│   └── notificacao_service.py  email, SMS e push (hoje simulados)
├── middlewares/
│   ├── auth.py             token administrativo
│   └── error_handler.py    tratamento central de erros
├── .env.example            variáveis de configuração
├── requirements.txt
└── README.md
```

## Contract Impact

Métodos, paths e respostas de sucesso permanecem, exceto:

| Endpoint | Hoje | Depois | Motivo |
|---|---|---|---|
| GET /usuarios, GET /usuarios/<id> | inclui `senha` | sem `senha` | achado 5 |
| GET /health | inclui `secret_key`, `db_path` e `debug` | sem esses campos | achado 5 |
| POST /admin/reset-db, POST /admin/query | abertos | 403 sem token administrativo válido | achado 2 |
| POST /admin/query | aceita qualquer SQL | só uma instrução de leitura | achado 2 |
| GET /usuarios, GET /usuarios/<id>, GET /pedidos, GET /relatorios/vendas | abertos | exigem token apenas se ele estiver configurado | achado 7 |
| Todos, em erro interno | 500 com `str(e)` | 500 com mensagem genérica | achado 16 |
| Rotas com body ou filtro de preço | 500 para entrada inválida | 400 (415 se o Content-Type não for JSON) | achados 15 e 16 |
| GET /produtos/busca | `preco_min=0` e `preco_max=0` ignorados | filtro aplicado | achado 15 |
| PUT /produtos/<id> | aceita nome e categoria inválidos | 400, com as regras do POST | achados 14 e 15 |
| POST /pedidos | aceita quantidade ≤ 0, usuário inexistente e estoque estourado por itens repetidos | 400 | achados 9 e 15 |
| PUT /pedidos/<id>/status | 200 para pedido inexistente | 404 | achado 15 |
| POST /usuarios | aceita email repetido | 409 | achado 17 |
| DELETE /produtos/<id> | apaga produto com pedidos, que passam a exibir "Desconhecido" | desativa o produto, e o pedido mantém o nome | achado 17 |

A configuração padrão também muda: debug desligado e host local, ajustáveis por ambiente (achado 12).

================================
Total: 23 findings
================================
