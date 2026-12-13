#!/usr/bin/env python3
"""Verificação de contrato HTTP: grava o comportamento da API original e compara com a refatorada.

Uso:
    contract_check.py record  <projeto> <base_url> <arquivo.json>
    contract_check.py compare <projeto> <base_url> <arquivo.json>

<projeto>: code-smells-project | ecommerce-api-legacy | task-manager-api

Os cenários alteram dados: rode sempre contra um banco recém-criado (e, no
task-manager-api, depois do seed.py). Se a variável ADMIN_TOKEN estiver definida, ela vai
no header X-Admin-Token. Só usa a biblioteca padrão.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

J = "application/json"
TS = re.compile(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(\.\d+)?")

ITEM = {"produto_id": 2, "quantidade": 2}
PRODUTO = {"nome": "Livro D'Ávila", "preco": 10.5, "estoque": 5, "categoria": "livros"}
CHECKOUT = {"usr": "Gui", "eml": "gui@fullcycle.com.br", "pwd": "senhaforte", "c_id": 2, "card": "4111222233334444"}

SCENARIOS = {
    "code-smells-project": [
        ("GET", "/"), ("GET", "/health"),
        ("GET", "/produtos"), ("GET", "/produtos/1"), ("GET", "/produtos/999"),
        ("GET", "/produtos/busca?q=Gamer"),
        ("GET", "/produtos/busca?categoria=moveis&preco_min=100&preco_max=2000"),
        ("GET", "/produtos/busca?preco_min=abc"),
        ("GET", "/produtos/busca?q=%27%20OR%201%3D1%20--"),
        ("POST", "/produtos", {"nome": "Caneca", "descricao": "x", "preco": 10.5, "estoque": 5, "categoria": "geral"}),
        ("POST", "/produtos", PRODUTO),
        ("POST", "/produtos", {"preco": 1, "estoque": 1}),
        ("POST", "/produtos", {"nome": "ab", "estoque": 1}),
        ("POST", "/produtos", {"nome": "ab", "preco": 1}),
        ("POST", "/produtos", {"nome": "ab", "preco": -1, "estoque": 1}),
        ("POST", "/produtos", {"nome": "ab", "preco": 1, "estoque": -1}),
        ("POST", "/produtos", {"nome": "a", "preco": 1, "estoque": 1}),
        ("POST", "/produtos", {"nome": "a" * 201, "preco": 1, "estoque": 1}),
        ("POST", "/produtos", {"nome": "ab", "preco": 1, "estoque": 1, "categoria": "zzz"}),
        ("PUT", "/produtos/1", {"nome": "Notebook 2", "preco": 5000, "estoque": 9, "categoria": "informatica"}),
        ("PUT", "/produtos/1", {"nome": "Notebook 2"}),
        ("PUT", "/produtos/999", {"nome": "x", "preco": 1, "estoque": 1}),
        ("GET", "/produtos/1"),
        ("DELETE", "/produtos/10"), ("DELETE", "/produtos/10"),
        ("GET", "/usuarios"), ("GET", "/usuarios/1"), ("GET", "/usuarios/999"),
        ("POST", "/usuarios", {"nome": "Ana", "email": "ana@x.com", "senha": "abc123"}),
        ("POST", "/usuarios", {"nome": "Ana"}),
        ("POST", "/login", {"email": "admin@loja.com", "senha": "admin123"}),
        ("POST", "/login", {"email": "ana@x.com", "senha": "abc123"}),
        ("POST", "/login", {"email": "ana@x.com", "senha": "errada"}),
        ("POST", "/login", {"email": "admin@loja.com' --", "senha": "x"}),
        ("POST", "/login", {"email": ""}),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": [ITEM, {"produto_id": 1, "quantidade": 1}]}),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": []}),
        ("POST", "/pedidos", {"itens": [ITEM]}),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 999, "quantidade": 1}]}),
        ("POST", "/pedidos", {"usuario_id": 2, "itens": [{"produto_id": 2, "quantidade": 9999}]}),
        ("GET", "/pedidos"), ("GET", "/pedidos/usuario/2"), ("GET", "/pedidos/usuario/3"),
        ("GET", "/produtos/2"),
        ("PUT", "/pedidos/1/status", {"status": "aprovado"}),
        ("PUT", "/pedidos/1/status", {"status": "zzz"}),
        ("GET", "/relatorios/vendas"),
        ("GET", "/nao-existe"), ("DELETE", "/produtos"),
        ("POST", "/admin/query", {"sql": "SELECT COUNT(*) AS n FROM produtos"}),
        ("POST", "/admin/query", {}),
        ("POST", "/admin/reset-db"),
        ("GET", "/health"),
    ],
    "ecommerce-api-legacy": [
        ("GET", "/api/admin/financial-report"),
        ("POST", "/api/checkout", CHECKOUT),
        ("POST", "/api/checkout", {"usr": "João", "eml": "joao@teste.com", "pwd": "123", "c_id": 1, "card": "5111222233334444"}),
        ("POST", "/api/checkout", {"usr": "João"}),
        ("POST", "/api/checkout", dict(CHECKOUT, c_id=999)),
        ("POST", "/api/checkout", dict(CHECKOUT, c_id=1)),
        ("POST", "/api/checkout", {"usr": "Leonan", "eml": "leonan@fullcycle.com.br", "pwd": "123", "c_id": 2, "card": "4000"}),
        ("GET", "/api/admin/financial-report"),
        ("DELETE", "/api/users/1"), ("DELETE", "/api/users/999"),
        ("GET", "/api/admin/financial-report"),
        ("GET", "/nao-existe"),
    ],
    "task-manager-api": [
        ("GET", "/"), ("GET", "/health"),
        ("GET", "/tasks"), ("GET", "/tasks/1"), ("GET", "/tasks/999"),
        ("GET", "/tasks/stats"), ("GET", "/tasks/search?q=bug"),
        ("GET", "/tasks/search?status=pending&priority=1&user_id=1"), ("GET", "/tasks/search?priority=abc"),
        ("POST", "/tasks", {"title": "Nova task", "priority": 2, "user_id": 1, "category_id": 1, "due_date": "2020-01-01", "tags": ["a", "b"]}),
        ("POST", "/tasks", {"title": "Mínima"}),
        ("POST", "/tasks", {}), ("POST", "/tasks", {"description": "x"}),
        ("POST", "/tasks", {"title": "ab"}), ("POST", "/tasks", {"title": "a" * 201}),
        ("POST", "/tasks", {"title": "abc", "status": "zzz"}), ("POST", "/tasks", {"title": "abc", "priority": 9}),
        ("POST", "/tasks", {"title": "abc", "user_id": 999}), ("POST", "/tasks", {"title": "abc", "category_id": 999}),
        ("POST", "/tasks", {"title": "abc", "due_date": "01/01/2020"}),
        ("PUT", "/tasks/11", {"status": "done", "title": "Editada", "tags": "x,y", "due_date": None}),
        ("PUT", "/tasks/11", {"title": "ab"}), ("PUT", "/tasks/11", {"status": "zzz"}),
        ("PUT", "/tasks/11", {"priority": 0}), ("PUT", "/tasks/11", {"user_id": 999}),
        ("PUT", "/tasks/11", {"due_date": "zzz"}), ("PUT", "/tasks/11", {}), ("PUT", "/tasks/999", {"title": "abc"}),
        ("GET", "/tasks/11"),
        ("DELETE", "/tasks/12"), ("DELETE", "/tasks/12"),
        ("GET", "/users"), ("GET", "/users/1"), ("GET", "/users/999"), ("GET", "/users/1/tasks"), ("GET", "/users/999/tasks"),
        ("POST", "/users", {"name": "Ana", "email": "ana@x.com", "password": "abc123"}),
        ("POST", "/users", {"name": "Ana", "email": "ana@x.com", "password": "abc123"}),
        ("POST", "/users", {"email": "b@x.com", "password": "abc123"}), ("POST", "/users", {"name": "B", "password": "abc123"}),
        ("POST", "/users", {"name": "B", "email": "b@x.com"}), ("POST", "/users", {"name": "B", "email": "zzz", "password": "abc123"}),
        ("POST", "/users", {"name": "B", "email": "b@x.com", "password": "abc"}),
        ("POST", "/users", {"name": "B", "email": "b@x.com", "password": "abc123", "role": "zzz"}),
        ("POST", "/login", {"email": "joao@email.com", "password": "1234"}),
        ("POST", "/login", {"email": "ana@x.com", "password": "abc123"}),
        ("POST", "/login", {"email": "ana@x.com", "password": "errada"}),
        ("POST", "/login", {"email": "zz@x.com", "password": "abc"}), ("POST", "/login", {"email": "ana@x.com"}),
        ("PUT", "/users/4", {"name": "Ana 2", "password": "nova1", "active": False}),
        ("PUT", "/users/4", {"email": "joao@email.com"}), ("PUT", "/users/4", {"email": "zzz"}),
        ("PUT", "/users/4", {"role": "zzz"}), ("PUT", "/users/4", {"password": "a"}), ("PUT", "/users/999", {"name": "x"}),
        ("POST", "/login", {"email": "ana@x.com", "password": "nova1"}),
        ("GET", "/categories"), ("POST", "/categories", {"name": "Docs"}), ("POST", "/categories", {"color": "#fff"}),
        ("PUT", "/categories/5", {"name": "Docs 2", "color": "#111111"}), ("PUT", "/categories/999", {"name": "x"}),
        ("DELETE", "/categories/5"), ("DELETE", "/categories/5"),
        ("GET", "/reports/summary"), ("GET", "/reports/user/1"), ("GET", "/reports/user/999"),
        ("DELETE", "/users/2"), ("DELETE", "/users/2"),
        ("GET", "/tasks/stats"), ("GET", "/reports/summary"),
        ("GET", "/nao-existe"),
    ],
}


def call(base, method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": J} if data else {}
    if os.environ.get("ADMIN_TOKEN"):
        headers["X-Admin-Token"] = os.environ["ADMIN_TOKEN"]
    req = urllib.request.Request(base + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            status, raw = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read().decode()
    try:
        payload = json.loads(raw)
    except ValueError:
        payload = raw
    return {"status": status, "body": normalize(payload)}


def normalize(v):
    if isinstance(v, dict):
        return {k: normalize(x) for k, x in v.items()}
    if isinstance(v, list):
        items = [normalize(x) for x in v]
        # O relatório financeiro original sai em ordem não determinística (callbacks concorrentes).
        if items and all(isinstance(x, dict) and "course" in x for x in items):
            items.sort(key=lambda x: x["course"])
        return items
    return TS.sub("<ts>", v) if isinstance(v, str) else v


def diff(a, b, at="body"):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in b:
                out.append(f"{at}.{k}: removido (era {a[k]!r})")
            elif k not in a:
                out.append(f"{at}.{k}: novo ({b[k]!r})")
            else:
                out += diff(a[k], b[k], f"{at}.{k}")
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, f"{at}[{i}]")]
    return [] if a == b else [f"{at}: {str(a)[:120]!r} -> {str(b)[:120]!r}"]


def main():
    if len(sys.argv) != 5 or sys.argv[1] not in ("record", "compare") or sys.argv[2] not in SCENARIOS:
        sys.exit(__doc__)
    mode, project, base, path = sys.argv[1:]
    base = base.rstrip("/")
    results = []
    for step in SCENARIOS[project]:
        method, url = step[0], step[1]
        body = step[2] if len(step) > 2 else None
        results.append({"request": f"{method} {url}", "sent": body, **call(base, method, url, body)})
    if mode == "record":
        with open(path, "w") as f:
            json.dump(results, f, ensure_ascii=False, indent=1)
        print(f"{len(results)} respostas gravadas em {path}")
        return
    with open(path) as f:
        expected = json.load(f)
    same = 0
    for old, new in zip(expected, results):
        d = [] if old["status"] == new["status"] else [f"status: {old['status']} -> {new['status']}"]
        d += diff(normalize(old["body"]), new["body"])
        if d:
            print(f"DIFF  {new['request']}  {json.dumps(new['sent'], ensure_ascii=False)[:90] if new['sent'] else ''}")
            for line in d:
                print(f"        {line}")
        else:
            same += 1
    print(f"\n{same}/{len(results)} respostas idênticas ao original; {len(results) - same} com diferença")


if __name__ == "__main__":
    main()
