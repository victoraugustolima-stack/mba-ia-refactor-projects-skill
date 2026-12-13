# Validação

Objetivo: provar que a aplicação refatorada responde como a original. "Compila" não é validação.

## 1. Preparar o ambiente

- Trabalhe em um diretório temporário fora do projeto (`mktemp -d`) para cópias, ambientes virtuais,
  bancos e logs. Não deixe artefatos no repositório.
- Instale as dependências pelo manifesto do projeto, em ambiente isolado.
- **Runtime ausente na máquina** (ex.: projeto Node sem `node`): use um container oficial da linguagem
  se houver Docker. Caso o volume montado apareça vazio dentro do container, copie os arquivos com
  `docker cp`. Não instale runtimes globalmente sem autorização.
- **Cópia feita no macOS para um container**: arquivos `._*` podem ir junto e confundir linters e
  contagens. Ignore-os ou copie com `COPYFILE_DISABLE=1`.
- **Porta ocupada**: não encerre o processo alheio. Use outra porta. Chame a aplicação por `127.0.0.1`,
  porque `localhost` pode resolver para IPv6 e cair em outro processo na mesma porta.
- Se for impossível executar, diga isso no resultado e marque ✗. Nunca presuma que funcionaria.

## 2. Baseline (antes de editar)

1. Copie o projeto original para o diretório temporário e suba a cópia com banco novo.
2. Escreva um roteiro de requisições cobrindo **todo** o inventário de endpoints:
   - caminho de sucesso de cada rota;
   - cada ramo de validação (campo ausente, valor inválido, recurso inexistente);
   - fluxos encadeados (criar → listar → alterar → apagar) e a leitura depois da escrita;
   - login certo e errado; uma rota inexistente.
3. Grave status e corpo de cada resposta, normalizando o que varia (datas, tokens, ordem não determinística).

## 3. Depois de refatorar

1. Suba a versão refatorada **pelo comando documentado no README**, com banco novo e sem arquivo
   `.env`: o padrão de desenvolvimento precisa funcionar direto após o clone.
2. Rode o mesmo roteiro e compare com o baseline.
3. Classifique cada diferença:
   - **correção intencional**, ligada a um achado do relatório → liste em Intentional Contract Changes;
   - **não prevista no Contract Impact, mas correta** → liste à parte, para o usuário saber que surgiu
     na implementação;
   - **regressão** → corrija e rode tudo de novo, do banco limpo.
4. Teste o que a refatoração introduziu: token administrativo ausente, errado e certo; aspas e `' OR 1=1`
   nos campos de texto; rollback de escrita com falha no meio; senha antiga ainda autenticando.
5. Olhe o log do servidor: nenhum traceback, aviso de deprecação ou dado sensível.

## 4. Varredura final de anti-patterns

Repita os sinais do catálogo sobre o código novo, no mínimo:

- SQL com concatenação ou interpolação de valores;
- literais de segredo; `debug` fixo;
- acesso a banco fora dos models; objeto HTTP em models;
- `except:`/`catch` vazio; `print`/`console.log`;
- imports e funções sem uso (use um linter se disponível, ex.: `pyflakes`, `eslint`);
- cada API deprecated listada no relatório.

Só marque "Zero anti-patterns remaining" se a varredura vier limpa. Se sobrar algo por decisão de
produto (ex.: exigir login em rotas que clientes atuais usam sem login), marque ✗ e descreva em Pending.

## 5. Limpeza

Encerre os processos e containers que você iniciou, apague o diretório temporário e confira com
`git status` (se houver git) que só restaram mudanças intencionais.
