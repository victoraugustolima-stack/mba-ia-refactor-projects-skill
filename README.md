# refactor-arch — Skill de refatoração arquitetural para MVC

Skill do Claude Code que analisa um projeto de backend, audita a arquitetura, gera um relatório e, depois
da confirmação humana, refatora o código para MVC e valida o resultado. Foi executada em três projetos
legados: dois em Python/Flask e um em Node.js/Express.

Enunciado do desafio: [repositório base](https://github.com/devfullcycle/mba-ia-refactor-projects-skill).

| Projeto | Achados | Respostas idênticas ao original | Aplicação funciona |
|---|---|---|---|
| [`code-smells-project`](code-smells-project) | 23 | 44 de 53 | sim |
| [`ecommerce-api-legacy`](ecommerce-api-legacy) | 21 | 10 de 12 | sim |
| [`task-manager-api`](task-manager-api) | 22 | 64 de 71 | sim |

Todas as respostas diferentes são correções intencionais, explicadas em [Resultados](#resultados).

## Análise Manual

Feita lendo o código dos três projetos **antes** de executar a skill. Ela serviu de base para o catálogo
de anti-patterns e, depois, de gabarito para conferir os relatórios. As linhas se referem ao código
original (commit `6d1ce62`).

### Projeto 1 — `code-smells-project` (Python/Flask, e-commerce)

Tem arquivos chamados `models` e `controllers`, mas a separação é só de nome: `models.py` junta SQL,
regra de negócio e formatação de quatro domínios.

| # | Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|---|
| M1 | CRITICAL | SQL Injection em quase todas as consultas, montadas por concatenação | `models.py:28`, `47-50`, `57-61`, `109-111`, `126-129`, `279-281`, `289-297` | Confirmado na prática: login com `admin@loja.com' --` e qualquer senha devolve 200. Nomes com aspas (`Livro D'Ávila`) derrubam o cadastro com 500 |
| M2 | CRITICAL | `/admin/query` executa SQL arbitrário e `/admin/reset-db` apaga tudo, ambos sem autenticação | `app.py:47-57`, `59-78` | Qualquer cliente lê, altera ou destrói o banco com uma requisição |
| M3 | CRITICAL | Senhas em texto puro e devolvidas pela API | `models.py:83`, `99`, `126-129`; `database.py:75-79` | `GET /usuarios` entrega a senha de todos |
| M4 | CRITICAL | `SECRET_KEY` hardcoded e exposta no `/health` | `app.py:7`; `controllers.py:289` | O segredo está no Git e também em uma rota pública |
| M5 | CRITICAL | God file: SQL, regra e formatação de 4 domínios | `models.py:1-314` | Nada pode ser testado isoladamente; mudança em pedidos mexe no arquivo de usuários |
| M6 | HIGH | Conexão SQLite global e compartilhada entre threads | `database.py:4-10` | Requisições simultâneas dividem a mesma transação: o `commit` de uma grava o meio da outra |
| M7 | HIGH | Pedido grava três tabelas sem rollback e checa o estoque antes de baixar | `models.py:133-169` | Erro no meio deixa escrita pendente na conexão global. O mesmo produto repetido na lista deixa o estoque negativo |
| M8 | HIGH | `debug=True` com `host="0.0.0.0"` | `app.py:8`, `88` | Expõe o console interativo do Werkzeug na rede |
| M9 | MEDIUM | Queries N+1 na listagem de pedidos (pedido → itens → produto) | `models.py:187-199`, `219-231` | 100 pedidos com 5 itens geram 601 consultas |
| M10 | MEDIUM | Serialização e validação duplicadas | `models.py:12-21`, `31-40`, `304-313`; `controllers.py:28-50`, `72-90` | A cópia já divergiu: a atualização não valida categoria nem tamanho do nome |
| M11 | MEDIUM | `try/except Exception` em todo handler devolvendo `str(e)` | `controllers.py` (todos os handlers) | Entrada inválida vira 500 e o cliente recebe detalhes internos |
| M12 | LOW | Faixas de desconto e listas de status e categorias soltas no código | `models.py:256-262`; `controllers.py:52`, `242` | A regra comercial fica escondida em números sem nome |
| M13 | LOW | `print` como log e imports sem uso | `controllers.py:8`, `208-210`; `database.py:2`; `models.py:2` | Sem nível nem destino configurável, e ruído na leitura |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

O nome do diretório fala em e-commerce, mas o domínio é um LMS: cursos, matrículas e pagamentos.

| # | Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|---|
| M1 | CRITICAL | `AppManager` cria o banco, define schema e seed, roteia, decide pagamento e formata relatório | `src/AppManager.js:4-139` | God Class: não há como testar a regra de checkout sem HTTP e banco |
| M2 | CRITICAL | Credenciais de produção hardcoded | `src/utils.js:2-5` | Senha de banco e chave `pk_live_` de pagamento versionadas no Git |
| M3 | CRITICAL | Número completo do cartão e chave do gateway no log | `src/AppManager.js:45` | Vaza dado de cartão a cada compra e viola o PCI DSS |
| M4 | CRITICAL | `badCrypto` não é hash: repete 2 caracteres de base64 | `src/utils.js:17-23` | Senhas com o mesmo começo têm o mesmo "hash", que é trivial de reverter. O seed grava `'123'` puro |
| M5 | HIGH | Relatório financeiro e exclusão de usuário sem autenticação | `src/AppManager.js:80`, `131` | Receita e nomes de alunos públicos; qualquer um apaga usuários |
| M6 | HIGH | Checkout grava usuário, matrícula, pagamento e auditoria sem transação | `src/AppManager.js:50-63`, `69-72` | Falha no pagamento deixa matrícula ativa sem cobrança. Cartão recusado já criou o usuário |
| M7 | HIGH | Callbacks aninhados e contadores manuais | `src/AppManager.js:37-77`, `83-128` | Erros ignorados deixam a requisição pendurada ou derrubam o processo, e a ordem do relatório varia |
| M8 | MEDIUM | Queries N+1 no relatório financeiro | `src/AppManager.js:89-127` | Uma consulta por curso e mais duas por matrícula |
| M9 | MEDIUM | Excluir usuário deixa matrículas e pagamentos órfãos | `src/AppManager.js:131-137` | A própria resposta admite o problema. O relatório passa a mostrar `Unknown` |
| M10 | MEDIUM | Validação incompleta no checkout | `src/AppManager.js:29-35`, `46`, `68` | Cartão numérico quebra no `startsWith`; senha ausente vira `"123456"` em silêncio |
| M11 | LOW | Nomes crípticos: `u`, `e`, `p`, `cid`, `cc` | `src/AppManager.js:29-33` | Obriga a decifrar o código para entender o fluxo |
| M12 | LOW | Cache global que ninguém lê e `totalRevenue` nunca usado | `src/utils.js:9-15`, `25` | Memória que só cresce e código morto |

### Projeto 3 — `task-manager-api` (Python/Flask, tarefas)

Já tem `models/`, `routes/`, `services/` e `utils/`, mas as rotas fazem o papel de controller e model, e
as camadas auxiliares quase não são usadas.

| # | Severidade | Problema | Onde | Por que é relevante |
|---|---|---|---|---|
| M1 | CRITICAL | Senhas com MD5 sem salt | `models/user.py:27-32` | Quebrável em segundos com tabelas prontas |
| M2 | CRITICAL | `to_dict` inclui o hash da senha, devolvido em 4 rotas | `models/user.py:21`; `routes/user_routes.py:33`, `85`, `129`, `209` | Combinado ao MD5, equivale a publicar as senhas |
| M3 | CRITICAL | `SECRET_KEY` e senha de SMTP hardcoded | `app.py:13`; `services/notification_service.py:9-10` | Credenciais versionadas no Git |
| M4 | HIGH | Token de login falso e previsível | `routes/user_routes.py:210` | `fake-jwt-token-<id>` pode ser forjado por qualquer um, e nenhuma rota o confere |
| M5 | HIGH | Regra, consulta e serialização dentro das rotas | `routes/task_routes.py:11-63`, `85-154`; `routes/report_routes.py:12-101` | Não existe controller: a regra só é testável via HTTP |
| M6 | MEDIUM | Queries N+1 | `routes/task_routes.py:41-57`; `routes/report_routes.py:53-68`, `161-163`; `routes/user_routes.py:22` | Listar N tasks dispara até 2N consultas extras |
| M7 | MEDIUM | Cálculo de atraso copiado 6 vezes, com `Task.is_overdue()` pronto e sem uso | `routes/task_routes.py:30-39`, `71-80`, `283-287`; `routes/user_routes.py:171-180`; `routes/report_routes.py:33-43`, `132-135` | Mudar a regra exige achar todas as cópias |
| M8 | MEDIUM | APIs deprecated ou legadas: `datetime.utcnow()` e `Query.get()` | `models/*.py`, `routes/*.py` | `utcnow` está deprecated desde o Python 3.12; `Query.get` é legada no SQLAlchemy 2.0 |
| M9 | MEDIUM | `except:` sem tipo e conversão sem validação | `routes/task_routes.py:62`, `236`, `261`; `utils/helpers.py:46-50` | Esconde erros reais, e `?priority=abc` gera 500 |
| M10 | LOW | Imports sem uso em quase todos os arquivos | `app.py:7`; `routes/task_routes.py:7`; `utils/helpers.py:3-7` | Ruído e falsa impressão de dependência |
| M11 | LOW | Constantes definidas em `helpers.py` e ignoradas; literais repetidos nas rotas | `utils/helpers.py:110-116`; `routes/task_routes.py:110`, `177` | Há duas fontes de verdade para os mesmos valores |
| M12 | LOW | `NotificationService` e `process_task_data` nunca são chamados | `services/notification_service.py`; `utils/helpers.py:57-108` | Código morto que parece funcionalidade |

## Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                         fluxo das 3 fases, regras e formatos de saída
└── references/
    ├── project-analysis.md          detecção de stack, banco, domínio e arquitetura
    ├── anti-patterns-catalog.md     24 anti-patterns com sinais, severidade e transformação
    ├── audit-report-template.md     formato do relatório
    ├── mvc-guidelines.md            responsabilidades de cada camada
    ├── refactoring-playbook.md      18 transformações com código antes/depois
    └── validation.md                baseline, comparação e varredura final
```

### Decisões de design

- **O `SKILL.md` diz o que fazer, e as referências guardam o conhecimento.** Cada fase manda ler só os
  arquivos de que precisa, o que poupa contexto.
- **A pausa encerra o turno.** A Fase 2 termina com a pergunta `[y/n]` e nenhum arquivo é escrito antes
  da resposta, nem o próprio relatório. A skill também proíbe o agente de responder por conta própria.
- **O contrato HTTP é a referência da validação.** A Fase 3 grava as respostas da aplicação original
  antes de editar e compara depois. Só muda de propósito a resposta que era o próprio problema, como a
  que devolvia a senha, e toda mudança dessas é listada.
- **Achado exige evidência.** As linhas citadas são relidas antes de imprimir, e ocorrências repetidas
  viram um só achado, para não inflar a contagem.
- **O resultado pode ter ✗.** O que depende de decisão de produto vai para *Pending* em vez de ser
  escondido atrás de um "zero anti-patterns".

### Anti-patterns do catálogo

| Severidade | Itens |
|---|---|
| CRITICAL (6) | SQL Injection, segredos hardcoded, God Class, senha em texto puro ou hash fraco, exposição de dados sensíveis, operação perigosa sem proteção |
| HIGH (6) | autenticação falsa, regra de negócio no controller, estado global mutável, acoplamento sem injeção de dependência, escrita sem transação, callback hell |
| MEDIUM (8) | N+1, duplicação, validação incompleta, tratamento de erro genérico, integridade referencial, **APIs deprecated**, configuração insegura, agregação em memória |
| LOW (4) | magic numbers, nomes ruins, código morto, log com `print` |

Parti da análise manual e generalizei: cada problema encontrado virou um conceito com sinais verificáveis
em várias linguagens. A severidade é um padrão ajustável pelo contexto. `debug=True`, por exemplo, sobe
para HIGH quando vem junto de `0.0.0.0`.

### Como a skill se mantém agnóstica de tecnologia

- A detecção segue uma ordem genérica: manifesto → lockfile → imports → extensão. Há tabelas para as
  stacks comuns e instruções para as que não estão nelas.
- Os sinais descrevem o conceito ("consulta dentro de laço"), não a sintaxe de um framework.
- O playbook alterna exemplos em Python e JavaScript e pede que sejam traduzidos para a stack do projeto.
- Nenhuma regra depende de nomes ou caminhos dos três projetos, embora vários exemplos do playbook sejam
  inspirados neles. As três cópias são idênticas.
- A estrutura alvo se adapta: cria as camadas no monólito e preserva o que já está certo no projeto
  parcialmente organizado.

### Desafios e soluções

| Desafio | Solução |
|---|---|
| Corrigir segurança sem quebrar clientes | Rota destrutiva nega por padrão. Rota de uso comum só exige token quando `ADMIN_TOKEN` está definido, com aviso no boot |
| Trocar o hash sem invalidar as senhas existentes | O playbook exige migração: MD5 regravado no primeiro login (projeto 3) e senhas em texto puro convertidas no boot (projeto 1) |
| Máquina sem Node.js | A validação orienta usar um container quando falta o runtime |
| `sqlite3` 6 instala, mas não sobe no container (exige GLIBC 2.38) | A skill voltou à versão 5 e registrou a pendência. O playbook ganhou a regra de só trocar versão major se o boot passar |
| Porta 5000 ocupada pelo AirPlay no macOS | Regra para não encerrar processo alheio e usar `127.0.0.1` ou outra porta |
| Ordem do relatório financeiro varia na versão original | Respostas normalizadas antes da comparação |

A skill atingiu os critérios na primeira execução em cada projeto. Depois das três, ajustei `validation.md`
e `refactoring-playbook.md` com o que apareceu (binário nativo, porta, cópia no macOS e mudanças não
previstas). Não repeti as execuções depois desses ajustes.

## Resultados

### Achados por severidade

| Projeto | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---|---|---|---|---|
| `code-smells-project` | 6 | 6 | 7 | 4 | **23** | [audit-project-1.md](reports/audit-project-1.md) |
| `ecommerce-api-legacy` | 5 | 7 | 4 | 5 | **21** | [audit-project-2.md](reports/audit-project-2.md) |
| `task-manager-api` | 4 | 4 | 9 | 5 | **22** | [audit-project-3.md](reports/audit-project-3.md) |

A skill não teve acesso à análise manual e encontrou os 37 problemas dela: 13 de 13, 12 de 12 e 12 de 12.
Também achou problemas que eu não tinha listado:

- **Projeto 1:** pedido com quantidade negativa é aceito e aumenta o estoque; cancelar não devolve estoque.
- **Projeto 2:** a validação fraca que eu tinha apontado derruba o processo inteiro; dá para comprar na conta de outra pessoa
  sabendo só o email.
- **Projeto 3:** `user_id: 0` grava uma task ligada a um usuário inexistente.

### Antes e depois

**Projeto 1 — `code-smells-project`**: 4 arquivos → camadas por domínio

```
ANTES                         DEPOIS
app.py  (rotas + SQL)         app.py                 create_app: monta as dependências
controllers.py                config/settings.py     leitura de ambiente
models.py  (4 domínios)       models/                um por domínio + conexão, schema e seed
database.py (global)          controllers/           um por domínio
                              views/                 rotas e serialização
                              services/              notificações
                              middlewares/           auth e erros
```

**Projeto 2 — `ecommerce-api-legacy`**: God Class → camadas

```
ANTES                         DEPOIS (src/)
src/app.js                    app.js, createApp.js   entrada e composition root
src/AppManager.js (tudo)      config/settings.js     leitura de ambiente
src/utils.js (segredos)       models/                um por entidade + conexão, schema e relatório
                              services/              checkout, pagamento e senha
                              controllers/  routes/  entrada e saída HTTP
                              middlewares/  utils/   auth, async, erros e logger
```

**Projeto 3 — `task-manager-api`**: estrutura mantida, camadas completadas

```
ANTES                         DEPOIS
app.py                        app.py                 create_app
models/ (só entidades)        models/                + consultas, regras e transações
routes/ (faziam tudo)         routes/                só mapeamento e serialização; categorias separadas
services/ (código morto)      controllers/           novo: validação e orquestração
utils/ (sem uso)              middlewares/, config/  novos: auth, erros e ambiente
                              utils/                 só o que é usado
```

### Validação independente

Além da validação da própria skill, escrevi [`contract_check.py`](validation/contract_check.py). Ele
gravou as respostas das APIs originais **antes** da refatoração e depois as comparou com as novas.

| Projeto | Idênticas | O que mudou de propósito |
|---|---|---|
| 1 | 44/53 | senha e `SECRET_KEY` fora das respostas (4); injeção no login: 200 → 401; texto com apóstrofo: 500 → funciona (2, e a contagem de produtos sobe 1 como consequência); `preco_min=abc`: 500 → 400 |
| 2 | 10/12 | excluir usuário: mensagem corrigida; usuário inexistente: 200 → 404 |
| 3 | 64/71 | hash da senha fora das respostas (5, duas delas com token agora assinado); `priority=abc`: 500 → 400; 404 em JSON |

Saídas completas: [projeto 1](validation/result-project-1.txt), [projeto 2](validation/result-project-2.txt)
e [projeto 3](validation/result-project-3.txt). No projeto 1 a comparação usa `ADMIN_TOKEN`; sem ele, as duas
rotas `/admin` respondem 403. Bancos criados pelas versões antigas dos projetos 1 e 3 também foram testados:
o login com a senha antiga continua funcionando.

### Logs das aplicações rodando

```text
# Projeto 1 — python app.py
WARNING __main__: ADMIN_TOKEN não definido: rotas /admin bloqueadas e leituras administrativas (...) abertas
INFO models.schema: Banco da versão anterior migrado
 * Running on http://127.0.0.1:5201
$ curl -X POST .../login -d '{"email":"x@x.com","senha":"velha1"}'
{"dados":{"email":"x@x.com","id":4,"nome":"X","tipo":"cliente"},"mensagem":"Login OK","sucesso":true} 200

# Projeto 2 — npm start
WARN ADMIN_TOKEN não definido: relatório financeiro e exclusão de usuários estão sem proteção
INFO Frankenstein LMS rodando na porta 3000...
INFO Checkout concluído matricula=2 usuario=2 curso=2        # antes: cartão e chave do gateway no log

# Projeto 3 — python app.py
 * Running on http://127.0.0.1:5203
INFO:controllers.task_controller:Task criada id=11
INFO:controllers.user_controller:Usuário criado id=4
```

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|:-:|:-:|:-:|
| **Fase 1 — Análise** | | | |
| Linguagem detectada corretamente | ✅ | ✅ | ✅ |
| Framework detectado corretamente | ✅ | ✅ | ✅ |
| Domínio descrito corretamente | ✅ | ✅ | ✅ |
| Número de arquivos condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 |
| **Fase 2 — Auditoria** | | | |
| Relatório segue o template | ✅ | ✅ | ✅ |
| Cada achado tem arquivo e linhas | ✅ | ✅ | ✅ |
| Achados ordenados por severidade | ✅ | ✅ | ✅ |
| Mínimo de 5 achados | ✅ 23 | ✅ 21 | ✅ 22 |
| Detecção de APIs deprecated | ✅ nenhuma em uso | ✅ 9 pacotes npm | ✅ `utcnow`, `Query.get` |
| Pausa e pede confirmação | ✅ | ✅ | ✅ |
| **Fase 3 — Refatoração** | | | |
| Diretórios seguem MVC | ✅ | ✅ | ✅ |
| Configuração em módulo próprio, sem hardcoded | ✅ | ✅ | ✅ |
| Models abstraem os dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ | ✅ | ✅ |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Entry point claro | ✅ | ✅ | ✅ |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| Endpoints originais respondem | ✅ 19 | ✅ 3 | ✅ 22 |

### Comportamento em stacks diferentes

- **Flask monolítico:** o foco foi criar camadas e fechar falhas de segurança. O nome `models.py` não
  enganou a classificação ("camadas aparentes").
- **Express:** a skill trocou callbacks por `async/await`, criou uma fila de transações para a conexão
  única e tratou erros assíncronos, que o Express 4 não captura. As APIs deprecated vieram do lockfile,
  não do código.
- **Flask parcialmente organizado:** preservou `models/`, `routes/` e os nomes existentes, criou a camada
  de controllers que faltava e reduziu consultas (`GET /tasks`, de 17 para 1).

### Pendências conhecidas

- **Login não é exigido nas rotas comuns** dos projetos 1 e 3. Exigir quebraria os clientes atuais.
- **`ADMIN_TOKEN` precisa ser definido** antes de expor qualquer uma das APIs. Sem ele, relatórios e
  listagens administrativas continuam abertos, e também as exclusões nos projetos 2 e 3.
- **Projeto 1:** cancelar pedido ainda não devolve estoque nem sai do faturamento.
- **Projeto 2:** checkout em conta existente não confere a senha, e o `sqlite3` 5 mantém dependências deprecated.
- **Projeto 3:** listagens sem paginação e categorias com nome repetido.
- Os segredos antigos continuam no histórico do Git e devem ser considerados vazados.

## Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado (`claude auth login`)
- Python 3 (validado no 3.14)
- Node.js (validado no 24) ou Docker

### Executar a skill

Os projetos deste repositório já estão refatorados. Para ver a skill agir sobre o código original, use uma
cópia do commit inicial:

```bash
git worktree add ../legado 6d1ce62
for p in code-smells-project ecommerce-api-legacy task-manager-api; do cp -R $p/.claude ../legado/$p/; done
```

Depois, a partir da raiz deste repositório, em cada projeto:

```bash
(cd ../legado/code-smells-project && claude "/refactor-arch --report ../reports/audit-project-1.md")
(cd ../legado/ecommerce-api-legacy && claude "/refactor-arch --report ../reports/audit-project-2.md")
(cd ../legado/task-manager-api && claude "/refactor-arch --report ../reports/audit-project-3.md")
```

A skill mostra a análise e o relatório e para em `Proceed with refactoring (Phase 3)? [y/n]`. Para usar em
outro projeto, copie a pasta `.claude/skills/refactor-arch/` para dentro dele.

> **Como estas execuções foram feitas:** com agentes do Claude Code em sessões isoladas, um por projeto, e
> não pelo comando `claude` no terminal, cujo login estava expirado. As instruções seguidas foram as mesmas
> da skill. Cada agente parou na Fase 2, e a confirmação foi dada pelo Claude que coordenava o trabalho,
> depois de conferir cada relatório.

### Validar a refatoração

Suba a aplicação com banco novo em um terminal e rode o verificador em outro, a partir da raiz.

**Projeto 1**

```bash
cd code-smells-project && rm -f loja.db && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && ADMIN_TOKEN=teste PORT=5201 .venv/bin/python app.py
```
```bash
ADMIN_TOKEN=teste python3 validation/contract_check.py compare code-smells-project http://127.0.0.1:5201 validation/baseline-project-1.json
```

**Projeto 2**

```bash
cd ecommerce-api-legacy && npm install && npm start
```
```bash
python3 validation/contract_check.py compare ecommerce-api-legacy http://127.0.0.1:3000 validation/baseline-project-2.json
```

Sem Node.js instalado, troque o primeiro comando por:

```bash
docker run --rm -p 3000:3000 -v "$PWD/ecommerce-api-legacy":/src:ro node:24-bookworm-slim sh -c 'cp -R /src /app && cd /app && npm install && npm start'
```

**Projeto 3**

```bash
cd task-manager-api && rm -f instance/tasks.db && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python seed.py && PORT=5203 .venv/bin/python app.py
```
```bash
python3 validation/contract_check.py compare task-manager-api http://127.0.0.1:5203 validation/baseline-project-3.json
```

O resultado esperado é o dos arquivos `validation/result-project-*.txt`: só as diferenças intencionais.
Reinicie com banco novo antes de repetir, porque os cenários criam e apagam dados.
