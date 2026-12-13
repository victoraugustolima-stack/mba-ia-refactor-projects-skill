================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2 (4.22.1 no lockfile)
Files:   3 analyzed | 180 lines of code
Date:    2026-12-13

## Summary
CRITICAL: 5 | HIGH: 7 | MEDIUM: 4 | LOW: 5

## Findings

### 1. [CRITICAL] God Class (AP-03)
File: src/AppManager.js:4-139
Description: `AppManager` abre o banco (construtor), cria schema e seed (`initDb`) e, em `setupRoutes`, registra as rotas, valida a entrada, decide o pagamento, executa o SQL, calcula a receita e formata a resposta. Atende sozinha usuários, cursos, matrículas, pagamentos e auditoria.
Impact: qualquer mudança no checkout, no relatório ou no schema mexe na mesma classe, e nenhuma parte pode ser testada sem subir Express e SQLite.
Recommendation: dividir por domínio e camada em models, services, controllers e routes, e apagar a classe original (T-03).

### 2. [CRITICAL] Credenciais hardcoded (AP-02)
File: src/utils.js:2-4
Description: o objeto `config` traz literais para `dbUser` ("admi..."), `dbPass` ("senh...") e `paymentGatewayKey` ("pk_l...", prefixo de chave live).
Impact: quem tem acesso ao repositório tem a senha e a chave do gateway. Como já foram versionadas, devem ser tratadas como comprometidas.
Recommendation: remover `dbUser` e `dbPass`, que nada usa, e ler do ambiente o que restar, sem fallback literal, com `.env.example` (T-01). Rotacionar as credenciais, o que é ação do responsável e não do código.

### 3. [CRITICAL] Cartão e chave do gateway gravados em log (AP-05)
File: src/AppManager.js:45
Description: `console.log` imprime o número completo do cartão (`cc`) e `config.paymentGatewayKey` a cada checkout que chega ao pagamento, inclusive nos recusados.
Impact: dados de cartão dos alunos e a chave do gateway ficam em texto puro em todo lugar que colete o stdout.
Recommendation: registrar apenas identificadores (matrícula, usuário, curso) e nunca a chave; se for preciso citar o cartão, só os 4 últimos dígitos (T-05).

### 4. [CRITICAL] Senha com hash caseiro, senha padrão silenciosa e seed em texto puro (AP-04)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: `badCrypto` repete os 2 primeiros caracteres do base64 da senha e corta em 10, sem salt. O resultado depende só dos 12 primeiros bits: na execução, "senhaforte" e "senha" geraram o mesmo valor, assim como "123" e "123456". O checkout ainda aplica `p || "123456"` quando `pwd` não vem, e o seed grava a senha '123' em texto puro.
Impact: há no máximo 4096 valores possíveis para todas as senhas; um vazamento da tabela `users` expõe as contas, e quem não informou senha recebe uma conhecida sem saber.
Recommendation: usar `crypto.scrypt` com salt e `timingSafeEqual`, gravar hash também no seed e exigir `pwd` ao criar usuário. O banco é recriado a cada boot, então não há migração (T-04).

### 5. [CRITICAL] Exclusão de usuário e relatório administrativo sem proteção (AP-06)
File: src/AppManager.js:131-137, src/AppManager.js:80-129
Description: `DELETE /api/users/:id` apaga qualquer usuário e `GET /api/admin/financial-report` devolve receita e nomes de alunos, ambos sem autenticação ou autorização. A exclusão define a severidade; a leitura, isolada, seria HIGH.
Impact: qualquer cliente que alcance a porta apaga usuários percorrendo ids sequenciais e lê o faturamento com o nome e o valor pago por cada aluno.
Recommendation: middleware de autorização por `X-Admin-Token`, comparado em tempo constante, nas duas rotas. As duas são usadas hoje sem login (`api.http`), então a proteção vale quando `ADMIN_TOKEN` estiver definido, com aviso no boot quando não estiver (T-06).

### 6. [HIGH] Regra de negócio dentro das rotas (AP-08)
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: o handler do checkout (51 linhas) busca o curso, cria o usuário, aprova ou recusa o cartão, matricula, grava o pagamento e audita. O do relatório (50 linhas) calcula a receita por curso e monta a lista de alunos.
Impact: aprovação de pagamento e cálculo de receita só podem ser testados ou reaproveitados por requisição HTTP.
Recommendation: mover o fluxo para um service de checkout, isolar o pagamento em um service próprio, deixar as consultas nos models e reduzir os controllers a entrada e saída (T-08).

### 7. [HIGH] Validação incompleta que derruba o processo (AP-15)
File: src/AppManager.js:29-35, src/AppManager.js:46, src/AppManager.js:68, src/utils.js:20, src/AppManager.js:132
Description: o checkout só verifica presença (linha 35), não tipo. `card` numérico quebra em `cc.startsWith` e `pwd` numérico quebra em `Buffer.from`. Os dois erros ocorrem dentro de callbacks do sqlite3, fora do alcance do Express. O `id` da exclusão também não é validado.
Impact: confirmado em execução: uma única requisição com `"card": 4111` ou `"pwd": 123` encerra o processo Node. Como o banco é em memória, todas as matrículas e pagamentos são perdidos. Severidade elevada de MEDIUM para HIGH por ser negação de serviço sem autenticação e com perda de dados.
Recommendation: validar presença e tipo na borda antes de qualquer consulta, respondendo 400 "Bad Request" (T-14).

### 8. [HIGH] Checkout em conta existente sem verificar a senha (fora do catálogo)
File: src/AppManager.js:40, src/AppManager.js:66-75
Description: quando o e-mail já existe, o fluxo segue com `processPaymentAndEnroll(user.id)` e ignora `pwd`. Confirmado em execução: checkout com o e-mail do usuário do seed e senha errada respondeu 200.
Impact: quem souber o e-mail de um aluno cria matrículas e pagamentos em nome dele.
Recommendation: verificar a senha contra o hash novo (T-04) e responder 401 se não conferir. Isso passa a recusar clientes que hoje são aceitos, portanto é decisão de produto: por padrão fica em Pending na Fase 3 e só será aplicado se você pedir na resposta.

### 9. [HIGH] Checkout em várias escritas sem transação (AP-11)
File: src/AppManager.js:50-63, src/AppManager.js:69-72
Description: usuário, matrícula, pagamento e auditoria são quatro `INSERT` independentes, sem transação nem rollback. O usuário é criado antes da decisão do pagamento.
Impact: falha ao gravar o pagamento deixa o aluno matriculado sem registro de cobrança, e cartão recusado deixa um usuário cadastrado sem compra.
Recommendation: decidir o pagamento antes de gravar e fazer todas as escritas em uma transação com rollback, serializando as transações porque a conexão é única (T-10).

### 10. [HIGH] Callback hell e fluxo assíncrono frágil (AP-12)
File: src/AppManager.js:37-77, src/AppManager.js:83-128, src/AppManager.js:133-136
Description: o checkout aninha até 5 callbacks de banco. O relatório controla o término com os contadores manuais `coursesPending` e `enrPending`, e repete o bloco de conclusão nas linhas 96-98 e 119-121. O `err` é recebido e ignorado nas linhas 57, 92, 104, 106 e 133.
Impact: erro na consulta da linha 92 deixa `enrollments` indefinido e derruba o processo na linha 93. A ordem dos cursos depende de qual callback termina primeiro: em execução, o relatório começou com "Docker" no boot e com "Clean Architecture" depois das compras.
Recommendation: encapsular o driver em promises, usar async/await e encaminhar erros com `asyncHandler` (T-11).

### 11. [HIGH] Acoplamento forte, sem injeção de dependência (AP-10)
File: src/AppManager.js:2, src/AppManager.js:5-8, src/app.js:8-14
Description: o construtor de `AppManager` instancia `sqlite3.Database` e o módulo importa `config` e as funções de `utils` diretamente. Importar `app.js` já abre o banco, roda o seed e escuta a porta.
Impact: não há como testar com outro banco, outro gateway ou outra porta, nem importar a aplicação sem subi-la.
Recommendation: criar a factory `createApp(deps)`, injetar banco, models e services, e deixar `listen` só na entrada, mantendo `npm start` funcionando (T-09).

### 12. [HIGH] Estado global mutável (AP-09)
File: src/utils.js:9-15, src/utils.js:25, src/AppManager.js:59
Description: `globalCache` recebe uma chave `last_checkout_<userId>` por usuário, sem limite nem expiração, e ninguém a lê. `totalRevenue` é exportado por valor, então quem importa nunca veria uma atualização.
Impact: a memória cresce com o número de compradores sem nenhum benefício, e `totalRevenue` induz a erro quem tentar usá-lo, pois vale sempre 0.
Recommendation: remover o cache, `logAndCache` e `totalRevenue` em vez de encapsulá-los (T-09, T-18).

### 13. [MEDIUM] N+1 e agregação em memória no relatório financeiro (AP-13, AP-20)
File: src/AppManager.js:83-127
Description: uma consulta lista os cursos, outra por curso busca matrículas e mais duas por matrícula buscam usuário e pagamento (1 + C + 2M consultas). A receita é somada em JavaScript nas linhas 108-110.
Impact: com 10 cursos e 1.000 matrículas, um acesso ao relatório dispara 2.011 consultas na mesma conexão usada pelo checkout.
Recommendation: uma consulta com `LEFT JOIN` e `ORDER BY`, agrupada por curso no model (T-12).

### 14. [MEDIUM] Tratamento de erro repetido e sem handler central (AP-16)
File: src/AppManager.js:38, src/AppManager.js:41, src/AppManager.js:51, src/AppManager.js:55, src/AppManager.js:70, src/AppManager.js:84, src/AppManager.js:133-135, src/app.js:5-10
Description: cada callback repete `if (err) return res.status(500).send(...)` sem registrar o erro. A linha 38 transforma falha de banco em 404 "Curso não encontrado", a exclusão responde sucesso mesmo com erro, e `app.js` não registra middleware de erro.
Impact: falhas de banco não deixam rastro para diagnóstico e, em dois casos, chegam ao cliente como "não encontrado" ou como sucesso.
Recommendation: erros de domínio tipados e um middleware central de 4 argumentos, preservando os textos atuais e registrando a causa no log (T-15).

### 15. [MEDIUM] Integridade referencial ignorada (AP-17)
File: src/AppManager.js:12-16, src/AppManager.js:133-135
Description: `user_id`, `course_id` e `enrollment_id` não têm `FOREIGN KEY`, não há `PRAGMA foreign_keys` e `users.email` não é `UNIQUE`, embora o checkout o use como identificador. A própria resposta da exclusão admite que matrículas e pagamentos "ficaram sujos".
Impact: após excluir o usuário 1, as matrículas continuam apontando para um id inexistente (o relatório mostra "Unknown"). Dois checkouts simultâneos com o mesmo e-mail novo podem criar contas duplicadas.
Recommendation: declarar `FOREIGN KEY` e `UNIQUE` e ativar o pragma. Na exclusão, usar `ON DELETE SET NULL` em `enrollments.user_id`: pagamentos e receita são preservados e o relatório continua mostrando "Unknown" (T-10).

### 16. [MEDIUM] Porta e banco fixos no código (AP-19)
File: src/utils.js:6, src/AppManager.js:7
Description: a porta 3000 e o banco `:memory:` são literais, sem opção de configuração.
Impact: todo restart apaga usuários, matrículas e pagamentos, e não dá para trocar porta ou usar banco em arquivo sem editar o código.
Recommendation: ler `PORT` e o caminho do banco do ambiente, mantendo 3000 e `:memory:` como padrão (T-01).

### 17. [LOW] Dependências transitivas deprecated (AP-18)
File: package.json:11, package-lock.json:37, package-lock.json:164, package-lock.json:767, package-lock.json:831, package-lock.json:1078, package-lock.json:1482, package-lock.json:1573, package-lock.json:1722, package-lock.json:2117
Description: `sqlite3` 5.1.7 traz 9 pacotes marcados como deprecated no lockfile: `prebuild-install` e `tar` como dependências diretas dele, e os demais pela cadeia opcional do `node-gyp` 8.
Impact: avisos a cada `npm install`; o próprio lockfile informa que as versões usadas de `tar` e `glob` têm vulnerabilidades divulgadas. O efeito fica na instalação, não no atendimento das requisições.
Recommendation: avaliar `sqlite3` 6.0.1 (versão atual no npm), por ser troca de versão major, validando boot e endpoints e conferindo o que restar no lockfile (T-16).

### 18. [LOW] Magic numbers e strings (AP-21)
File: src/AppManager.js:46, src/AppManager.js:48, src/AppManager.js:68, src/AppManager.js:108, src/utils.js:19-22
Description: o prefixo "4" que aprova o cartão, os status "PAID" e "DENIED", a senha "123456" e os números 10000, 2 e 10 de `badCrypto` aparecem soltos na lógica.
Impact: a regra de aprovação não está explícita, e um erro de digitação em "PAID" zeraria a receita sem gerar erro.
Recommendation: constantes nomeadas para status e prefixo aprovado; os demais somem com o achado 4 (T-17).

### 19. [LOW] Nomes obscuros (AP-22)
File: src/AppManager.js:29-33, src/AppManager.js:26, src/AppManager.js:52, src/AppManager.js:89, src/AppManager.js:102, src/utils.js:17
Description: `u`, `e`, `p`, `cid`, `cc`, `enr`, `enrId` e `c` não dizem o que guardam; `self` e `this` se alternam para o mesmo objeto; `badCrypto` descreve o defeito e não a função.
Impact: a leitura do checkout exige voltar às linhas 29-33 para saber o que cada letra representa.
Recommendation: nomes expressivos no código interno. Os campos `usr`, `eml`, `pwd`, `c_id` e `card` são contrato e serão traduzidos na borda (T-17).

### 20. [LOW] Código morto (AP-23)
File: src/utils.js:2-3, src/utils.js:5, src/utils.js:10, src/utils.js:25, src/AppManager.js:2
Description: `dbUser`, `dbPass` e `smtpUser` nunca são lidos; `totalRevenue` é importado em `AppManager.js` e não usado; `globalCache` é exportado sem que ninguém o importe.
Impact: sugere integrações com banco externo e SMTP que não existem e mantém uma senha no código sem necessidade.
Recommendation: remover (T-18).

### 21. [LOW] Log com console.log (AP-24)
File: src/utils.js:13, src/app.js:13
Description: mensagens saem direto por `console.log`, sem nível nem formato. O log da linha 45 de `AppManager.js` está no achado 3.
Impact: não é possível filtrar erros nem reduzir o volume de log por ambiente.
Recommendation: logger pequeno com níveis, sem dependência nova, injetado onde for necessário (T-18).

## Deprecated APIs
| API em uso | Local | Situação | Equivalente moderno |
|---|---|---|---|
| `@npmcli/move-file` 1.1.2 (transitiva) | package-lock.json:37 | deprecated no npm | `@npmcli/fs` |
| `are-we-there-yet` 3.0.1 (transitiva) | package-lock.json:164 | deprecated, sem suporte | eliminar atualizando `sqlite3`/`node-gyp` |
| `gauge` 4.0.4 (transitiva) | package-lock.json:767 | deprecated, sem suporte | eliminar atualizando `sqlite3`/`node-gyp` |
| `glob` 7.2.3 (transitiva) | package-lock.json:831 | deprecated, versão sem suporte e com vulnerabilidades divulgadas | versão atual de `glob` |
| `inflight` 1.0.6 (transitiva) | package-lock.json:1078 | deprecated, com vazamento de memória | `lru-cache` |
| `npmlog` 6.0.2 (transitiva) | package-lock.json:1482 | deprecated, sem suporte | eliminar atualizando `sqlite3`/`node-gyp` |
| `prebuild-install` 7.1.3 (transitiva) | package-lock.json:1573 | deprecated, sem manutenção | depende do mantenedor do `sqlite3` |
| `rimraf` 3.0.2 (transitiva) | package-lock.json:1722 | deprecated, versões anteriores à 4 sem suporte | `rimraf` 4 ou superior |
| `tar` 6.2.1 (transitiva) | package-lock.json:2117 | deprecated, versão sem suporte e com vulnerabilidades divulgadas | versão atual de `tar` |

No código do projeto não há API deprecated. Foram verificados os itens de Node.js, JavaScript e Express do catálogo: o código usa `Buffer.from`, `substring`, `express.json()`, `res.status().send()` e `app.delete()`, todos atuais.

## Proposed Structure
```
src/
├── config/        settings: toda leitura de ambiente
├── models/        conexão, schema e seed; um arquivo por entidade (user, course, enrollment, payment, auditLog) e a consulta do relatório
├── services/      checkout (fluxo que cruza vários models), pagamento (integração externa) e hash de senha
├── controllers/   checkout, relatório e usuário: entrada, orquestração e status
├── routes/        método + path → controller, com a serialização da resposta
├── middlewares/   autorização administrativa, asyncHandler e handler central de erros
├── utils/         logger e erros de domínio
├── createApp.js   composition root: cria e injeta as dependências, sem abrir porta
└── app.js         entrada do `npm start`: inicializa o banco e sobe o servidor
```

`AppManager.js` e `utils.js` deixam de existir.

## Contract Impact
- `POST /api/checkout` com `card` ou `pwd` de tipo inválido: processo derrubado → 400 "Bad Request" (achado 7).
- `POST /api/checkout` de usuário novo sem `pwd`: 200 com senha "123456" → 400 "Bad Request" (achado 4).
- `POST /api/checkout` com falha de banco ao buscar o curso: 404 → 500 "Erro DB" (achado 14).
- `GET /api/admin/financial-report`: mesmas chaves e valores, com os cursos em ordem fixa por id em vez da ordem variável atual (achados 10 e 13).
- `DELETE /api/users/:id` existente: 200 mantido; o texto passa a "Usuário deletado", porque o atual descreve o defeito corrigido (achado 15).
- `DELETE /api/users/:id` inexistente ou inválido: 200 → 404 "Usuário não encontrado" (achado 7).
- `DELETE /api/users/:id` com falha de banco: 200 → 500 "Erro DB" (achado 14).
- `GET /api/admin/financial-report` e `DELETE /api/users/:id`: 403 sem `X-Admin-Token` válido, somente quando `ADMIN_TOKEN` estiver configurado (achado 5).

================================
Total: 21 findings
================================
