# Template do relatório de auditoria

Formato obrigatório da saída da Fase 2. Os títulos ficam em inglês e as descrições no idioma do projeto.

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome do projeto>
Stack:   <linguagem> + <framework e versão>
Files:   <N> analyzed | <N> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### 1. [CRITICAL] <nome do anti-pattern> (<ID do catálogo>)
File: <arquivo>:<início>-<fim>[, <arquivo>:<linha>, ...]
Description: <o que está errado neste código, citando nomes reais de funções e variáveis>
Impact: <consequência concreta para este sistema>
Recommendation: <o que fazer, apontando a transformação do playbook (T-xx)>

### 2. [CRITICAL] ...

## Deprecated APIs
| API em uso | Local | Situação | Equivalente moderno |
|---|---|---|---|
| <api> | <arquivo:linha> | <deprecated ou legada desde a versão X> | <substituto> |

## Proposed Structure
<árvore MVC proposta para a Fase 3, com uma linha sobre o papel de cada pasta>

## Contract Impact
<respostas que vão mudar de propósito e por quê; ou "Nenhuma">

================================
Total: <N> findings
================================
```

## Regras de preenchimento

- **Ordem**: CRITICAL, HIGH, MEDIUM, LOW. Numeração contínua, usada como referência na Fase 3.
- **File**: caminho relativo à raiz do projeto e linhas reais. Nunca "vários arquivos" nem "linhas aproximadas".
  Em achados de ausência (ex.: falta de validação), aponte a linha onde o elemento deveria estar.
- **Description**: específica. "Código mal organizado" não serve; "`criar_pedido` calcula o total,
  baixa estoque e grava três tabelas" serve.
- **Impact**: quem é afetado e como, sem frases genéricas.
- **Segredos**: não transcreva o valor completo de credenciais, porque o relatório costuma ser
  commitado. Mostre o nome da variável e, no máximo, os 4 primeiros caracteres.
- **Deprecated APIs**: a seção sempre existe. Se não houver, escreva "Nenhuma API deprecated encontrada"
  e diga o que foi verificado. O que estiver na tabela também aparece como um achado em Findings.
- **Contagens**: os números do Summary e o Total precisam bater com a lista. Confira antes de imprimir.
- **Mínimo**: menos de 5 achados em um projeto legado é sinal de leitura superficial. Releia com o
  catálogo ao lado antes de concluir, mas não invente achados para completar a conta.
