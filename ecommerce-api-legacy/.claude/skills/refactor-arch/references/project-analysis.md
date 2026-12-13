# Análise de projeto

Heurísticas para a Fase 1. O método é sempre o mesmo, do mais confiável para o menos confiável:
**manifesto → lockfile → imports → extensão dos arquivos**. Se dois sinais discordarem, vale o que o
código realmente importa, e a divergência vira um achado.

## 1. Linguagem e gerenciador de pacotes

| Manifesto | Linguagem | Onde está a versão |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | `python_requires`, `.python-version` |
| `package.json` | JavaScript (ou TypeScript se houver `tsconfig.json`) | `engines.node`, `.nvmrc` |
| `pom.xml`, `build.gradle(.kts)` | Java / Kotlin | `java.version`, `sourceCompatibility` |
| `go.mod` | Go | diretiva `go` |
| `Gemfile` | Ruby | `ruby "x.y"`, `.ruby-version` |
| `composer.json` | PHP | `require.php` |
| `*.csproj`, `*.sln` | C# | `TargetFramework` |
| `Cargo.toml` | Rust | `edition`, `rust-version` |

Sem manifesto: use a extensão dominante e registre a ausência de declaração de dependências como achado.

## 2. Framework

Procure a dependência no manifesto **e** confirme com o sinal no código:

| Framework | Dependência | Sinal no código |
|---|---|---|
| Flask | `flask` | `Flask(__name__)`, `Blueprint`, `add_url_rule`, `@app.route` |
| FastAPI | `fastapi` | `FastAPI()`, `APIRouter`, `@app.get` |
| Django | `django` | `manage.py`, `urlpatterns`, `settings.py` |
| Express | `express` | `express()`, `app.get/post/use`, `express.Router()` |
| NestJS | `@nestjs/core` | `@Module`, `@Controller` |
| Fastify / Koa | `fastify` / `koa` | `fastify()` / `new Koa()` |
| Spring Boot | `spring-boot-starter-web` | `@SpringBootApplication`, `@RestController` |
| Rails / Laravel | `rails` / `laravel/framework` | `config/routes.rb` / `routes/*.php` |
| Gin / Echo / net/http | `gin-gonic/gin` etc. | `gin.Default()`, `http.HandleFunc` |
| ASP.NET Core | SDK `Microsoft.NET.Sdk.Web` | `WebApplication.CreateBuilder`, `[ApiController]` |

Fora da tabela: identifique o objeto que registra rotas e o que escuta a porta. Isso basta para seguir.
Informe a versão declarada (`==`, `^`, lockfile). Ela decide quais APIs estão deprecated na Fase 2.

## 3. Banco de dados e acesso a dados

| Sinal | Conclusão |
|---|---|
| `sqlite3.connect`, `new sqlite3.Database`, `psycopg`, `pg`, `mysql2`, `database/sql` | driver direto, SQL no código |
| `db.Model`, `declarative_base`, `sequelize.define`, `@Entity`, `ActiveRecord`, `gorm.Model` | ORM |
| `knex(`, `select().from(` | query builder |
| `MongoClient`, `mongoose.Schema` | documento |
| `:memory:` | banco volátil: todo boot recomeça do seed |

Tabelas: extraia de `CREATE TABLE`, `__tablename__`, `@Table`, migrations ou schemas. Anote também
**onde** o schema e o seed são criados. Seed que roda no import ou no boot afeta a validação.

## 4. Contagem de arquivos

Conte com comando, só código-fonte da aplicação. Exclua dependências (`node_modules`, `venv`,
`vendor`), gerados (`dist`, `build`, `target`, `__pycache__`), lockfiles, `.git` e `.claude`:

```bash
find . -type f \( -name '*.py' -o -name '*.js' -o -name '*.ts' \) \
  -not -path '*/node_modules/*' -not -path '*/.venv/*' -not -path '*/venv/*' \
  -not -path '*/__pycache__/*' -not -path '*/.claude/*' -not -path '*/.git/*' -exec wc -l {} +
```

Troque as extensões conforme a linguagem detectada.

## 5. Inventário de endpoints

Registre cada rota como `MÉTODO path → handler (arquivo:linha)`. Cubra todas as formas de registro:
decorators, `add_url_rule`, `app.<método>`, routers montados com prefixo, anotações, arquivos de rotas.
Anote body, query params e status possíveis. Sem esse inventário não há como provar que nada quebrou.

## 6. Classificação da arquitetura

| Classificação | Como reconhecer |
|---|---|
| **Monolítica** | um ou poucos arquivos fazem rotas, regra e SQL; ou uma classe faz tudo |
| **Camadas aparentes** | há arquivos `models`/`controllers`, mas eles cruzam domínios ou misturam papéis |
| **Parcialmente em camadas** | pastas por papel existem, mas as rotas concentram regra, consulta e serialização |
| **MVC / em camadas** | cada papel isolado, dependências em uma só direção |

Não confie em nome de pasta. Para cada arquivo, responda quais destas coisas ele faz: recebe HTTP,
valida, decide regra, acessa dados, formata resposta, configura. Mais de duas indica mistura de papéis.
Verifique também se as camadas existentes são **usadas** (services e helpers que ninguém importa são comuns).

## 7. Domínio

Deduza de tabelas e rotas, não do nome do repositório. Descreva em uma frase com as entidades, por
exemplo "API de reservas de hotel (quartos, hóspedes, reservas)". Se o nome do projeto contradisser o
código, siga o código.
