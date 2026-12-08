# Vetor · Assistente Vera — Agente Financeiro com MCP (Projeto Final Bradesco/DIO)

Bootcamp **Bradesco — Agentes de IA do Zero à Prática** (DIO) · Módulo final
"Projeto Final: O Futuro do Banco Está Fora do Banco".
Projeto: **Levando o Banco para Onde o Cliente Já Está: Um Agente Financeiro com MCP**
(Expert: Bruno Vieira de Lima). Autor da entrega: Noé Idagi (`noejunior299`).

> **Demonstração · Dados fictícios.** Este repositório entrega a **Etapa 1** do
> guia do projeto: um chat em português que responde sobre contas, saldos e
> transações de um banco de teste, com dados **locais fictícios** servidos por
> um servidor MCP próprio. Nenhum dado bancário real é acessado, nenhuma
> credencial está versionada e nenhuma operação bancária de escrita existe.

## App publicado

**https://noejunior299.github.io/bradesco-agente-financeiro-mcp/**

Abra o link, toque numa sugestão (ex.: "Consultar meus saldos") ou digite a
pergunta. O aviso "Demonstração · Dados fictícios" aparece no topo e em
todas as respostas.

## Onde o cliente já está, o que o assistente responde e de onde vem cada dado

- **Onde o cliente está:** no app do banco digital fictício **Vetor**, na hora
  em que precisa entender o próprio dinheiro sem abrir extratos. O assistente
  **Vera** responde ali, em português simples, sem o cliente trocar de app.
- **O que ela responde:** lista de contas e tipos; saldo atual e disponível
  por conta (separando dinheiro de dívida e limite); últimas transações;
  gastos por categoria; resumo por período e por conta; e explicação da
  limitação quando a pergunta não tem suporte nos dados.
- **De onde vem cada dado:**
  - **Pluggy (documentação, MCP real consultado):** o conceito de Item, contas
    e transações, e os endpoints do Open Finance brasileiro, foram consultados
    no MCP oficial `https://mcp.pluggy.ai/mcp` (sem chave), com fontes —
    evidência em `prints/pluggy-mcp-evidencia.txt`.
  - **Plaid (dados fictícios de laboratório):** o caminho oficial (servidor
    `mcp-server-plaid` via `uvx`) foi executado e registrado em
    `prints/plaid-oficial-evidencia.txt`. Consultar dados reais de Sandbox
    exige `PLAID_CLIENT_ID`/`PLAID_SECRET` de uma conta do usuário em
    dashboard.plaid.com — ver "Bloqueio registrado" abaixo.
  - **Amostra local (o que o app usa de fato):** 4 contas nos valores da
    Etapa 1 do guia (p. 26) e 15 transações fictícias coerentes, em
    `mcp-server/data.json`, servidas pelo servidor MCP local
    `mcp-server/server.py` e espelhadas no chat (`index.html`).

## Como configurar os servidores MCP da Pluggy e da Plaid

### Pluggy — Streamable HTTP, sem chave (executado e comprovado)

Adicione nas configurações de MCP da sua IA (Codex ou outra) um servidor
Streamable HTTP:

```
URL: https://mcp.pluggy.ai/mcp
```

Confira com o comando `/mcp` da ferramenta e peça, por exemplo:
"O que é um Item na Pluggy? Explique o conceito, como ele se relaciona com
contas e transações." A ferramenta `query` responde em português com fontes
oficiais (evidência em `prints/pluggy-mcp-evidencia.txt`). As ferramentas de
consulta à documentação (`search_docs`, `get_api_endpoint`, `list_endpoints`
...) funcionam sem autenticação; as de dados de uma integração exigem a conta
Pluggy do usuário.

### Plaid — servidor oficial via uvx (executado; dados exigem chaves do usuário)

Passo a passo do guia, com o que foi efetivamente observado aqui:

```bash
# 1) Instalar o uv (já presente neste ambiente: uv/uvx disponiveis)
# 2) Subir o servidor oficial com pin reproduzivel (a versao mais nova
#    das dependencias quebra com ModuleNotFoundError: plaid.api):
uvx --python 3.12 --with plaid-python==27.0.0 mcp-server-plaid \
  --client-id <PLAID_CLIENT_ID_SANDBOX> --secret <PLAID_SECRET_SANDBOX>

# 3) Em Codex/outra IA, configurar o servidor STDIO equivalente:
#    comando = caminho absoluto do uvx
#    argumentos/ambiente = as duas chaves (somente locais, nunca versionadas)
```

Com as chaves Sandbox reais, o fluxo do guia é: criar um Item de teste
(`get_sandbox_access_token`, produto `transactions`, sem webhook), depois
`POST https://sandbox.plaid.com/accounts/get` e
`POST /transactions/get` (últimos 90 dias, paginando com `count`/`offset`),
apresentar contas, saldos e 5 transações recentes e extrair três padrões de
gasto. Sem webhook nesta versão: a consulta é manual.

### Servidor MCP local deste repositório (Etapa 1, sem chaves)

```bash
cd mcp-server
python3 server.py   # MCP stdio, somente leitura, sem dependencias alem da stdlib
```

Ferramentas expostas: `list_accounts`, `get_recent_transactions`,
`spending_by_category` e `summarize_movements`, sempre com a convenção Plaid
(positivo = saída; negativo = entrada) e pendentes separadas dos totais.
Testes de verdade:

```bash
python3 -m unittest discover -s tests -v   # 8 testes, sobem o servidor via subprocesso
```

Saída de demonstração (tabelas geradas executando o servidor):
`prints/mcp-server-tabelas.txt`.

## Especificação mandada ao Lovable e ajustes feitos depois

A especificação completa (Etapa 1, páginas 25-28 do guia adaptadas: marca
**Vetor**, assistente **Vera**, cenário de banco digital) está em
[`specs/lovable-spec.md`](specs/lovable-spec.md), pronta para colar no Lovable
como um único pedido.

**Ajuste de execução nesta entrega:** publicar dentro do Lovable exige uma
conta Lovable do usuário (signup externo), que não foi criada pelo agente.
Em vez disso, o chat da Etapa 1 foi construído como página estática
(`index.html`, sem build) e publicado via **GitHub Pages** a partir deste
repositório — mesmo critério de aceite do guia (modo demonstrável, aviso de
dados fictícios, nenhuma credencial no navegador). Colar a especificação no
Lovable continua sendo o caminho para gerar a versão Lovable do mesmo
produto; nada no chat publicado depende de um serviço pago.

## Melhoria escolhida

Das ideias do guia, foi escolhida **"Responder perguntas novas, como gasto por
categoria, período ou conta"**: o chat entende perguntas por categoria
(alimentação, transporte, transferências, dívidas, utilidades, saúde,
entretenimento, renda), por período (agosto/setembro de 2026) e por conta
(checking, saving, cartão, cartão empresarial), sempre recalculando os totais
sobre a mesma amostra e separando pendentes.

**Não** foi feita conversão para reais: os valores seguem em USD como
recebidos (`US$ 110,00`), conforme a regra do guia.

## Bloqueio específico registrado (Etapa 2 / dados Plaid reais)

- O servidor oficial `mcp-server-plaid` sobe com pin (`plaid-python==27.0.0`)
  e lista 4 ferramentas, mas criar o Item e ler contas/transações reais de
  Sandbox exige `PLAID_CLIENT_ID`/`PLAID_SECRET` obtidos numa conta de
  desenvolvedor em https://dashboard.plaid.com. Sem essas chaves do usuário,
  a API real rejeita a chamada (evidência: `INVALID_FIELD` com credencial
  dummy em `prints/plaid-oficial-evidencia.txt`). Nenhuma conta externa foi
  criada e nenhuma chave foi inventada.
- Para ativar a Etapa 2: crie a conta gratuita Plaid Sandbox, coloque as
  chaves **somente no backend** (variáveis de ambiente do servidor), crie o
  Item de teste e troque a fonte `data.json` pelas respostas de
  `/accounts/get` e `/transactions/get` — a camada de ferramentas já está
  desenhada para essa substituição.

## Estrutura do repositório

```
index.html                  Chat publicado (GitHub Pages) — Etapa 1
mcp-server/
  server.py                 Servidor MCP stdio local (somente leitura)
  data.json                 Amostra ficticia (4 contas, 15 transacoes)
tests/
  test_mcp_server.py        8 testes unittest do servidor MCP
specs/
  lovable-spec.md           Especificacao pronta para o Lovable (Etapa 1)
prints/
  pluggy-mcp-evidencia.txt  Consulta real ao MCP da Pluggy (com fontes)
  plaid-oficial-evidencia.txt  Execucao do mcp-server-plaid + bloqueio de chaves
  mcp-server-tabelas.txt    Tabelas geradas executando o servidor local
  chat-app.png              Print da conversa no app publicado
  chat-app-inicial.png      Print da abertura do app
README.md                   Este arquivo
```

## Reproduzir localmente

```bash
git clone https://github.com/noejunior299/bradesco-agente-financeiro-mcp.git
cd bradesco-agente-financeiro-mcp
python3 -m http.server 8000          # abre http://localhost:8000
python3 -m unittest discover -s tests -v
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"demo","version":"1.0.0"}}}' '{"jsonrpc":"2.0","method":"notifications/initialized"}' '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' | python3 mcp-server/server.py
```

## Checklist antes de submeter (conferido)

- [x] App publicado e avisando que os dados são fictícios (topo + respostas).
- [x] Nenhuma chave, token ou senha versionada ou em print (valores dummy de
      teste estão rotulados como dummy nos arquivos de evidência).
- [x] Todo arquivo/pasta citado neste README existe e tem conteúdo.
- [x] Link submetido à DIO é o do repositório (não o do app nem de arquivo).
- [x] Repositório público na conta `noejunior299`.
- [x] Nome do repositório legível, em minúsculas e sem acento:
      `bradesco-agente-financeiro-mcp`.

## Caminho de uma resposta (pergunta → ferramenta → resposta)

"Qual é o meu saldo?" → intenção de saldos no chat (ou a ferramenta
`list_accounts` no MCP) → a camada de leitura separa dinheiro disponível
(contas `depository`: disponível somado) de dívidas (cartões: saldo devedor;
no cartão empresarial, disponível é limite, não dinheiro) → a Vera responde
em português com tabela em USD e o aviso de demonstração. Saldo de cartão
aparece como dívida porque, em produtos de crédito, o saldo atual representa
o valor devido, não um depósito.
