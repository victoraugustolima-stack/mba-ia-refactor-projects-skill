# Playbook de refatoração

Padrões de transformação usados na Fase 3. Os exemplos alternam Python e JavaScript para deixar claro
que o conceito vale para qualquer stack: traduza para a linguagem do projeto e mantenha o estilo dele.

Regra geral: preserve método, path, status, chaves e mensagens, salvo quando a resposta for o problema.

| ID | Transformação | Resolve |
|---|---|---|
| T-01 | Extrair configuração para o ambiente | AP-02, AP-19 |
| T-02 | Parametrizar consultas | AP-01 |
| T-03 | Dividir God Class por domínio e camada | AP-03 |
| T-04 | Hash de senha com salt, com migração | AP-04 |
| T-05 | Serializar por lista de campos permitidos | AP-05 |
| T-06 | Proteger operações administrativas | AP-06 |
| T-07 | Token assinado com expiração | AP-07 |
| T-08 | Tirar regra de negócio do handler | AP-08 |
| T-09 | Injeção de dependência e factory | AP-09, AP-10 |
| T-10 | Transação e integridade | AP-11, AP-17 |
| T-11 | Callbacks para async/await | AP-12 |
| T-12 | Eliminar N+1 e agregar no banco | AP-13, AP-20 |
| T-13 | Unificar duplicação | AP-14 |
| T-14 | Validar na borda | AP-15 |
| T-15 | Tratamento de erros centralizado | AP-16 |
| T-16 | Substituir APIs deprecated | AP-18 |
| T-17 | Constantes e nomes expressivos | AP-21, AP-22 |
| T-18 | Remover código morto e usar logger | AP-23, AP-24 |

---

## T-01 — Extrair configuração para o ambiente

Antes:
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta"
app.run(host="0.0.0.0", port=5000, debug=True)
```
Depois:
```python
# config/settings.py
import os
import secrets

class Settings:
    def __init__(self, env=os.environ):
        self.debug = env.get("APP_DEBUG", "false").lower() == "true"
        self.host = env.get("HOST", "127.0.0.1")
        self.port = int(env.get("PORT", "5000"))
        self.secret_key = env.get("SECRET_KEY") or self._dev_secret(env)

    @staticmethod
    def _dev_secret(env):
        if env.get("APP_ENV") == "production":
            raise RuntimeError("SECRET_KEY é obrigatória em produção")
        return secrets.token_hex(32)  # válida só enquanto o processo viver
```
- Sem fallback literal para segredo: gere um aleatório em desenvolvimento e falhe em produção.
- Segredo que nada usa é removido, não movido para o ambiente.
- Crie `.env.example` com os nomes e **sem** valores reais. Confirme que `.env` está no `.gitignore`.
- O arquivo `.env` só é lido se houver um carregador. Se o projeto não tiver um, diga no README que as
  variáveis devem ser exportadas.
- Avise no resultado: segredo que já foi commitado está comprometido e precisa ser rotacionado.

## T-02 — Parametrizar consultas

Antes:
```python
query = "SELECT * FROM produtos WHERE 1=1"
if termo:
    query += " AND nome LIKE '%" + termo + "%'"
cursor.execute(query)
```
Depois:
```python
filtros, params = [], []
if termo:
    filtros.append("nome LIKE ?")
    params.append(f"%{termo}%")
where = f" WHERE {' AND '.join(filtros)}" if filtros else ""
conn.execute(f"SELECT * FROM produtos{where}", params)
```
Só fragmentos fixos escritos no código entram no texto do SQL. Valores sempre vão nos parâmetros.

## T-03 — Dividir God Class por domínio e camada

Antes:
```javascript
class AppManager {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
  initDb() { /* schema + seed */ }
  setupRoutes(app) { app.post('/api/checkout', (req, res) => { /* SQL + regra + resposta */ }); }
}
```
Depois:
```
src/models/database.js             conexão, schema e seed
src/models/userModel.js            SQL de usuários
src/controllers/checkoutController.js
src/routes/index.js                método + path → controller
src/app.js                         createApp(deps)
src/server.js                      sobe o servidor
```
Roteiro: liste as responsabilidades → agrupe por domínio → mova o acesso a dados → mova a regra →
reduza o handler a entrada e saída → apague a classe original.

## T-04 — Hash de senha com salt, com migração

Antes:
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
```
Depois:
```python
from werkzeug.security import check_password_hash, generate_password_hash

def set_password(self, pwd):
    self.password = generate_password_hash(pwd)

def check_password(self, pwd):
    return check_password_hash(self.password, pwd)
```
- Use o que a stack já oferece: Werkzeug no Flask, `crypto.scrypt` + `timingSafeEqual` no Node,
  `BCryptPasswordEncoder` no Spring.
- **Banco persistente com senhas antigas**: reconheça o formato legado na verificação e regrave com o
  hash novo no primeiro login bem-sucedido, senão os usuários atuais ficam de fora. Em banco
  recriado a cada boot isso é desnecessário.
- Confira o tamanho da coluna. Hashes modernos passam de 100 caracteres.
- Atualize o seed para gravar hash. Remova senha padrão silenciosa.

## T-05 — Serializar por lista de campos permitidos

Antes:
```python
return {"id": self.id, "email": self.email, "password": self.password}
```
Depois:
```python
CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo")

def usuario_view(usuario):
    return {campo: usuario[campo] for campo in CAMPOS_PUBLICOS}
```
Nos logs, registre identificadores, nunca o dado: `pagamento processado pedido=42`. Se precisar citar o
cartão, só os 4 últimos dígitos. Aqui a remoção do campo é mudança intencional de contrato.

## T-06 — Proteger operações administrativas

Antes:
```python
@app.route("/admin/reset-db", methods=["POST"])
def reset_database():
    apagar_tudo()
```
Depois:
```python
# middlewares/auth.py
def exige_admin(handler):
    @wraps(handler)
    def wrapper(*args, **kwargs):
        esperado = current_app.config["ADMIN_TOKEN"]
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not hmac.compare_digest(recebido.encode(), esperado.encode()):
            raise AcessoNegado()
        return handler(*args, **kwargs)
    return wrapper
```
- **Não remova a rota em silêncio.** Mantenha método e path e negue por padrão (403) enquanto o token
  não estiver configurado.
- Execução de SQL ou comando vindo do cliente: além do token, abra uma conexão **somente leitura**
  (`file:...?mode=ro` no SQLite) e aceite uma única instrução. Checar se o texto começa com `SELECT` não basta.
- Rota administrativa de **leitura** e rotas comuns que clientes usam hoje sem login: proteja quando
  `ADMIN_TOKEN` estiver definido e registre um aviso no boot quando não estiver. Liste em Pending que a
  proteção depende dessa configuração.

## T-07 — Token assinado com expiração

Antes:
```python
"token": "fake-jwt-token-" + str(user.id)
```
Depois:
```python
from itsdangerous import URLSafeTimedSerializer  # já vem com o Flask

def emitir_token(secret_key, user_id):
    return URLSafeTimedSerializer(secret_key, salt="auth").dumps({"user_id": user_id})
```
Mantenha a chave `token` na resposta. Acrescente a função de verificação só se alguma rota for usá-la.
Passar a exigir o token em rotas abertas quebra clientes: é decisão de produto, vai em Pending.

## T-08 — Tirar regra de negócio do handler

Antes:
```python
def relatorio():
    faturamento = somar_pedidos()
    if faturamento > 10000: desconto = faturamento * 0.1
    elif faturamento > 5000: desconto = faturamento * 0.05
    return jsonify({"desconto": desconto})
```
Depois:
```python
# models/relatorio_model.py
FAIXAS_DESCONTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))

def calcular_desconto(faturamento):
    for minimo, taxa in FAIXAS_DESCONTO:
        if faturamento > minimo:
            return faturamento * taxa
    return 0

# controllers/relatorio_controller.py
def vendas(self):
    return jsonify({"dados": self.relatorios.vendas(), "sucesso": True})
```
Teste de qualidade: a regra pode ser exercitada sem requisição HTTP e sem banco?

## T-09 — Injeção de dependência e factory

Antes:
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("loja.db", check_same_thread=False)
    return db_connection
```
Depois:
```python
def create_app(settings=None):
    settings = settings or Settings()
    app = Flask(__name__)
    database = Database(settings.database_path)   # abre uma conexão por requisição
    app.teardown_appcontext(database.close)
    produtos = ProdutoController(ProdutoModel(database))
    app.register_blueprint(criar_rotas(produtos))
    register_error_handlers(app)
    return app
```
Em JavaScript, o mesmo com funções: `const createCheckoutController = ({ checkoutService }) => ({ ... })`.
Cache global que ninguém lê é código morto: remova em vez de encapsular.

## T-10 — Transação e integridade

Antes:
```python
cursor.execute("INSERT INTO pedidos ...")
for item in itens:
    cursor.execute("INSERT INTO itens_pedido ...")
    cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()
```
Depois:
```python
with conn:  # commit no sucesso, rollback em qualquer exceção
    pedido_id = conn.execute("INSERT INTO pedidos (usuario_id, total) VALUES (?, ?)", (usuario_id, total)).lastrowid
    for item in itens:
        baixa = conn.execute(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
            (item["quantidade"], item["produto_id"], item["quantidade"]),
        )
        if baixa.rowcount == 0:
            raise EstoqueInsuficiente(item["produto_id"])
        conn.execute("INSERT INTO itens_pedido ...", (...))
```
- A condição no `UPDATE` fecha a corrida entre checar e baixar, e cobre produto repetido na lista.
- Com conexão única compartilhada em runtime assíncrono, transações de requisições simultâneas se
  misturam: serialize as transações com uma fila ou use uma conexão por transação.
- Declare `FOREIGN KEY` e `UNIQUE` no schema. No SQLite, ative `PRAGMA foreign_keys = ON` por conexão.
- `CREATE TABLE IF NOT EXISTS` não altera tabela existente: em banco persistente, restrição nova pede migração.
- Ao excluir pai com filhos, preserve o status de resposta e decida entre cascata e bloqueio. Registros
  financeiros não devem sumir em silêncio: explique a escolha no resultado.

## T-11 — Callbacks para async/await

Antes:
```javascript
db.get(sql1, [id], (err, course) => {
  db.run(sql2, [course.id], function (err) {
    db.run(sql3, [this.lastID], (err) => res.json({ ok: true }));
  });
});
```
Depois:
```javascript
const run = (sql, params = []) => new Promise((resolve, reject) => {
  db.run(sql, params, function (err) {
    if (err) reject(err);
    else resolve({ lastID: this.lastID, changes: this.changes });
  });
});

const course = await courseModel.findActive(id);
const enrollmentId = await enrollmentModel.create(userId, course.id);
```
No Express 4, erro em handler `async` não chega ao middleware: envolva com
`const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);`

## T-12 — Eliminar N+1 e agregar no banco

Antes:
```python
for t in Task.query.all():
    user = User.query.get(t.user_id)          # 1 consulta por task
done = Task.query.filter_by(status="done").count()   # 1 consulta por status
```
Depois:
```python
tasks = db.session.scalars(select(Task).options(joinedload(Task.user), joinedload(Task.category))).all()
por_status = dict(db.session.execute(select(Task.status, func.count()).group_by(Task.status)).all())
```
Com SQL direto, use um `JOIN` e agrupe na aplicação, ou busque os filhos com `WHERE pai_id IN (...)`.
Use `LEFT JOIN` para não perder pais sem filhos e mantenha a ordem da resposta original com `ORDER BY`.

## T-13 — Unificar duplicação

Antes: o mesmo dicionário de 8 campos montado em `listar`, `buscar` e `buscar_por_id`.

Depois:
```python
def _para_dict(row):
    return {campo: row[campo] for campo in CAMPOS}
```
Se a função comum já existe e não é usada (`is_overdue`, `validate_email`), use-a em vez de criar outra.
Antes de unir trechos parecidos, compare linha a linha: mensagens diferentes entre criar e atualizar
fazem parte do contrato e precisam ser preservadas.

## T-14 — Validar na borda

Antes:
```javascript
const status = req.body.card.startsWith('4') ? 'PAID' : 'DENIED';   // card numérico → exceção
```
Depois:
```javascript
function parseCheckout(body = {}) {
  const { usr: name, eml: email, pwd: password, c_id: courseId, card } = body;
  if (!name || !email || !courseId || !card) throw new ValidationError('Bad Request');
  if (typeof card !== 'string') throw new ValidationError('Bad Request');
  return { name, email, password, courseId, card };
}
```
Cubra presença, tipo, faixa e existência da referência. Mantenha a ordem e o texto das validações
atuais. Entrada inválida que antes gerava 500 passa a 400.

## T-15 — Tratamento de erros centralizado

Antes:
```python
def listar():
    try:
        return jsonify(model.listar()), 200
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
```
Depois:
```python
class AppError(Exception):
    status = 400
    def __init__(self, mensagem, **extra):
        super().__init__(mensagem)
        self.corpo = {"erro": mensagem, **extra}

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def erro_conhecido(e):
        return jsonify(e.corpo), e.status

    @app.errorhandler(HTTPException)
    def erro_http(e):
        return e   # preserva 404/405 do framework

    @app.errorhandler(Exception)
    def erro_inesperado(e):
        app.logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno"}), 500
```
No Express, middleware de 4 argumentos registrado por último. Sem o handler de `HTTPException`, o
genérico transforma 404 em 500.

## T-16 — Substituir APIs deprecated

Antes:
```python
created_at = db.Column(db.DateTime, default=datetime.utcnow)
task = Task.query.get(task_id)
```
Depois:
```python
def utcnow():
    """UTC sem tzinfo: mantém compatível o que já está gravado e o formato das respostas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utcnow)
task = db.session.get(Task, task_id)
```
Cuidado: trocar `utcnow()` por data com fuso quebra comparação com valores sem fuso vindos do banco e
muda o texto da resposta. Confirme a troca rodando com avisos de deprecação ativados.

Dependência deprecated que exige subir versão major: troque só se instalação, boot e endpoints
passarem de verdade. Pacote com binário nativo pode instalar e falhar no boot por falta de uma versão
da biblioteca do sistema. Nesse caso, mantenha a versão atual e registre o motivo em Pending.

## T-17 — Constantes e nomes expressivos

Antes:
```javascript
let cc = req.body.card;
let status = cc.startsWith("4") ? "PAID" : "DENIED";
```
Depois:
```javascript
const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });
const APPROVED_CARD_PREFIX = '4';
const status = cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
```
Renomeie só o que é interno. Campos do JSON (`usr`, `c_id`) são contrato: traduza na borda.

## T-18 — Remover código morto e usar logger

Antes:
```python
import os, sys, json, math
print("ERRO: " + str(e))
```
Depois:
```python
import logging
logger = logging.getLogger(__name__)
logger.exception("Falha ao criar pedido usuario_id=%s", usuario_id)
```
Confirme com busca que nada referencia o item antes de apagar, incluindo scripts e seeds. Dependência
declarada e nunca importada sai do manifesto. Mantenha o que já é usado por fora do código (README, CI).
