# Catálogo de anti-patterns

Cada item traz **sinais de detecção** verificáveis, a severidade padrão e a transformação do playbook
(`T-xx`). Os exemplos de sintaxe citam várias stacks, mas o que vale é o conceito: procure o
equivalente na linguagem detectada.

## Escala de severidade

| Nível | Critério |
|---|---|
| **CRITICAL** | Falha grave de arquitetura ou segurança: impede o funcionamento correto, expõe dados sensíveis ou viola completamente a separação de responsabilidades |
| **HIGH** | Forte violação de MVC ou SOLID que dificulta muito manutenção e testes |
| **MEDIUM** | Padronização, duplicação, validação ausente ou gargalo moderado de performance |
| **LOW** | Legibilidade, nomes, magic numbers, código morto |

**Ajuste pelo contexto.** A severidade abaixo é o padrão. Suba ou desça um nível se o impacto real
justificar e explique no achado. Exemplo: N+1 em tabela de 5 linhas fixas é LOW; em listagem principal, MEDIUM.

## Índice

| ID | Anti-pattern | Severidade | Transformação |
|---|---|---|---|
| AP-01 | SQL Injection / consulta por concatenação | CRITICAL | T-02 |
| AP-02 | Credenciais e segredos hardcoded | CRITICAL | T-01 |
| AP-03 | God Class / God File | CRITICAL | T-03 |
| AP-04 | Senha em texto puro ou com hash fraco | CRITICAL | T-04 |
| AP-05 | Exposição de dados sensíveis (resposta ou log) | CRITICAL | T-05 |
| AP-06 | Operação perigosa sem proteção | CRITICAL | T-06 |
| AP-07 | Autenticação falsa ou token previsível | HIGH | T-07 |
| AP-08 | Regra de negócio no controller ou na rota | HIGH | T-08 |
| AP-09 | Estado global mutável | HIGH | T-09 |
| AP-10 | Acoplamento forte, sem injeção de dependência | HIGH | T-09 |
| AP-11 | Escrita em várias etapas sem transação | HIGH | T-10 |
| AP-12 | Callback hell / fluxo assíncrono frágil | HIGH | T-11 |
| AP-13 | Queries N+1 | MEDIUM | T-12 |
| AP-14 | Código duplicado | MEDIUM | T-13 |
| AP-15 | Validação de entrada ausente ou incompleta | MEDIUM | T-14 |
| AP-16 | Tratamento de erro repetido, genérico ou que vaza detalhes | MEDIUM | T-15 |
| AP-17 | Integridade referencial ignorada | MEDIUM | T-10 |
| AP-18 | APIs deprecated | MEDIUM | T-16 |
| AP-19 | Configuração insegura de execução | MEDIUM | T-01 |
| AP-20 | Agregação feita em memória | MEDIUM | T-12 |
| AP-21 | Magic numbers e strings | LOW | T-17 |
| AP-22 | Nomes ruins ou inconsistentes | LOW | T-17 |
| AP-23 | Código morto e imports sem uso | LOW | T-18 |
| AP-24 | Log com `print` / `console.log` | LOW | T-18 |

---

## CRITICAL

### AP-01 — SQL Injection / consulta por concatenação
- Texto SQL montado com `+`, f-string, `%`, `.format()`, template literal ou `String.format` contendo variável.
- `LIKE '%" + termo + "%'`; `WHERE 1=1` seguido de `query += ...`.
- ORM com `raw()`, `text()`, `$queryRawUnsafe`, `whereRaw` interpolando valor.
- **Não é achado**: placeholders (`?`, `%s`, `:nome`, `$1`) com parâmetros separados; nome de coluna vindo de lista fixa.

### AP-02 — Credenciais e segredos hardcoded
- Atribuições literais a nomes com `secret`, `key`, `password`, `pass`, `token`, `pwd`, `credential`, `dsn`.
- Prefixos conhecidos: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`, `-----BEGIN`; URL com `usuario:senha@host`.
- Segredo com fallback literal: `os.getenv("SECRET_KEY", "minha-chave")`.
- Senha de seed de desenvolvimento **não** é CRITICAL; registre como LOW se for relevante.

### AP-03 — God Class / God File
- Uma classe ou arquivo faz três ou mais de: roteamento, regra de negócio, SQL, schema/seed, formatação, configuração.
- Um mesmo arquivo atende vários domínios sem relação.
- Nomes como `Manager`, `Helper`, `Utils` com muitos papéis. Tamanho é indício, não critério.

### AP-04 — Senha em texto puro ou com hash fraco
- Senha gravada como veio da requisição; comparação `senha = ?` no SQL ou `==` com o valor do banco.
- `md5`, `sha1`, `sha256` sem salt; base64 ou algoritmo caseiro usado como "hash".
- Senha padrão aplicada em silêncio (`pwd || "123456"`).

### AP-05 — Exposição de dados sensíveis
- Serializador que inclui `password`, `senha`, `hash`, `secret`, `token` interno.
- Log com número de cartão, senha, chave de API ou corpo inteiro da requisição.
- Health check ou erro que devolve segredo, caminho de arquivo, stack trace ou SQL.

### AP-06 — Operação perigosa sem proteção
- Endpoint que executa SQL, comando ou código recebido do cliente.
- Reset, limpeza ou exclusão em massa, relatórios administrativos, sem autenticação.
- Rota com `admin`, `debug`, `internal`, `reset` sem middleware de autorização.
- Operação destrutiva ou execução arbitrária: CRITICAL. Leitura administrativa sem proteção: HIGH.

---

## HIGH

### AP-07 — Autenticação falsa ou token previsível
- Token montado com id ou texto fixo (`'fake-jwt-' + id`), sem assinatura nem expiração.
- Login que devolve token que nenhuma rota verifica.
- Cliente escolhe o próprio papel no cadastro (`role`/`tipo` vindo do body sem restrição).

### AP-08 — Regra de negócio no controller ou na rota
- Handler com cálculo, decisão de domínio, transição de status ou várias consultas.
- Handler com mais de ~30 linhas, ou que importa o ORM/driver diretamente.
- Efeitos colaterais (email, SMS, pagamento) escritos dentro do handler.
- Regra que só pode ser testada fazendo uma requisição HTTP.

### AP-09 — Estado global mutável
- `global x`; variável de módulo reatribuída; cache em objeto global sem limite nem expiração.
- Conexão de banco única criada sob demanda e compartilhada entre threads (`check_same_thread=False`).
- Estado exportado por valor (`module.exports = { total }`): quem importa nunca vê a atualização.

### AP-10 — Acoplamento forte, sem injeção de dependência
- Classe que instancia as próprias dependências (`new Database()` no construtor).
- Função que busca conexão ou serviço em um módulo global em vez de recebê-lo.
- Criar a aplicação tem efeito colateral no import (abrir banco, rodar seed), o que impede testar sem isso.

### AP-11 — Escrita em várias etapas sem transação
- Dois ou mais `INSERT`/`UPDATE` dependentes sem transação explícita nem rollback no erro.
- Verificação e baixa separadas (checar estoque e só depois subtrair) sem condição no `UPDATE`.
- Retorno de erro no meio do fluxo deixando registro órfão.

### AP-12 — Callback hell / fluxo assíncrono frágil
- Três ou mais callbacks aninhados; contadores manuais (`pending--`) para saber quando responder.
- Parâmetro `err` recebido e ignorado; resposta enviada dentro de laço; promise sem `await` nem `catch`.
- Resultado em ordem que depende de qual callback termina primeiro.

---

## MEDIUM

### AP-13 — Queries N+1
- Consulta dentro de `for`, `forEach`, `map` ou compreensão.
- Relacionamento lazy acessado em laço (`len(u.tasks)`, `order.items`) sem eager loading.
- Uma contagem por item da lista.

### AP-14 — Código duplicado
- O mesmo bloco de conversão linha → dicionário, validação ou cálculo em dois ou mais lugares.
- Função utilitária pronta que ninguém usa enquanto o código a reimplementa.
- Listas de valores válidos repetidas.

### AP-15 — Validação de entrada ausente ou incompleta
- Acesso a campo do body sem checar presença ou tipo (`dados["x"]`, `cc.startsWith`).
- `int(param)` ou `float(param)` sem tratar erro: entrada inválida vira 500 em vez de 400.
- Criação valida e atualização não; quantidade negativa ou zero aceita; id inexistente respondendo sucesso.

### AP-16 — Tratamento de erro repetido, genérico ou que vaza detalhes
- `try/except` igual em todos os handlers; `except:` sem tipo; `catch` vazio.
- `str(e)` ou `err.message` devolvido ao cliente.
- Nenhum handler central (`errorhandler`, middleware de 4 argumentos, `@ControllerAdvice`).

### AP-17 — Integridade referencial ignorada
- Colunas `*_id` sem `FOREIGN KEY`, ou SQLite sem `PRAGMA foreign_keys = ON`.
- Exclusão que deixa registros órfãos; coluna que deveria ser `UNIQUE` sem a restrição.

### AP-18 — APIs deprecated
Verifique a versão declarada e procure os usos abaixo. A lista não é exaustiva: avalie também outras
APIs que você saiba estarem obsoletas na versão detectada.

| Stack | API obsoleta | Equivalente moderno |
|---|---|---|
| Python ≥ 3.12 | `datetime.utcnow()`, `utcfromtimestamp()` | `datetime.now(timezone.utc)` |
| Python | `imp`, `distutils`, `pkg_resources` | `importlib`, `setuptools`, `importlib.metadata` |
| SQLAlchemy ≥ 2.0 | `Model.query.get(id)`, `Query.get()` | `db.session.get(Model, id)` |
| SQLAlchemy ≥ 2.0 | `Model.query...` (legada), `declarative_base` de `ext` | `db.session.execute(select(...))`, `orm.DeclarativeBase` |
| Flask ≥ 2.3 | `before_first_request`, `FLASK_ENV`, `flask.Markup`, `JSONEncoder` | código no factory, `--debug`, `markupsafe.Markup`, `json.provider` |
| Flask ≥ 3.1 | `flask.__version__` | `importlib.metadata.version("flask")` |
| Node.js | `new Buffer()`, `url.parse()`, `fs.exists()`, `util.isArray()` | `Buffer.from()`, `new URL()`, `fs.existsSync()`/`access`, `Array.isArray()` |
| JavaScript | `substr()`, `escape()`/`unescape()` | `slice()`, `encodeURIComponent()` |
| Express | `body-parser` avulso, `res.send(status, body)`, `req.param()`, `app.del()` | `express.json()`, `res.status().send()`, `req.params/body/query`, `app.delete()` |
| npm | pacotes com `"deprecated"` no lockfile (`request`, `rimraf@3`, `glob@7`, ...) | versão atual ou pacote sucessor |
| Java / Spring | `WebSecurityConfigurerAdapter`, `javax.*`, `new Date(...)` | `SecurityFilterChain`, `jakarta.*`, `java.time` |
| Go | `ioutil.*` | `os.*`, `io.*` |
| PHP / Ruby | `mysql_*`, `each()` / `File.exists?` | PDO, `foreach` / `File.exist?` |

Comandos úteis: `grep -n '"deprecated"' package-lock.json` e `python -W error::DeprecationWarning`.
Diferencie na redação **deprecated** (emite aviso ou tem remoção anunciada) de **legada** (funciona,
mas o fornecedor recomenda outra). Dependência deprecated que chega por transitividade é LOW.

### AP-19 — Configuração insegura de execução
- `debug=True` fixo no código, sobretudo com `host="0.0.0.0"` (no Flask, expõe o console do Werkzeug).
- CORS liberado para qualquer origem sem ser configurável; porta, host e caminho do banco fixos no código.
- `debug=True` combinado com `0.0.0.0` permite execução remota de código: suba para HIGH.

### AP-20 — Agregação feita em memória
- Carrega a tabela inteira para contar, somar ou filtrar na linguagem.
- Uma consulta `COUNT` por valor de status em vez de `GROUP BY`.

---

## LOW

### AP-21 — Magic numbers e strings
- Faixas de desconto, limites de tamanho, status e categorias literais no meio da lógica.

### AP-22 — Nomes ruins ou inconsistentes
- Variáveis de uma letra fora de laço curto (`u`, `e`, `p`), abreviações obscuras (`cid`, `cc`, `enr`).
- Nome que sombreia builtin (`id`, `type`, `list`); mistura de idiomas ou estilos; nome que não diz o que faz.

### AP-23 — Código morto e imports sem uso
- Import, função, constante ou dependência declarada que nada referencia. Confirme com busca antes de afirmar.

### AP-24 — Log com `print` / `console.log`
- Saída direta em vez de logger com nível. Se contiver dado sensível, o achado é AP-05.
