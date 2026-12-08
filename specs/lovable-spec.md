# Especificação do chat (Etapa 1) — pronta para colar no Lovable

Adaptada das páginas 25-28 do guia prático do projeto (bootcamp Bradesco/DIO),
com o cenário desta entrega no lugar dos campos desfocados da marca.

## Objetivo e contexto

Crie uma aplicação web chamada **Vetor**, com um chat para consultar contas,
saldos e transações e entender gastos em linguagem simples. Será uma
demonstração educacional de IA, MCP e APIs financeiras. Todos os registros
bancários serão fictícios.

Vetor é a marca da interface. A instituição e os dados de origem continuam
identificados corretamente como fictícios. Antes desta etapa, já consultamos a
documentação da Pluggy pelo MCP real (`https://mcp.pluggy.ai/mcp`, sem chave),
subimos o servidor oficial `mcp-server-plaid` (via `uvx`, com pin
`plaid-python==27.0.0`) e registramos que as consultas de dados da Plaid
exigem as chaves Sandbox do usuário. Os MCPs locais não estarão automaticamente
conectados à aplicação web; o frontend precisará de um backend próprio para a
integração (Etapa 2).

## Identidade e experiência

- Nome: **Vetor**. Assistente: **Vera**. Idioma: português brasileiro.
- Estilo de banco digital simples e acolhedor, com verde profundo, branco e
  cinza claro. Monograma "V", boa legibilidade, espaçamento confortável,
  layout responsivo (desktop e celular).
- Aplicação com foco em conversa, não landing page. Manter a indicação
  "Demonstração · Dados fictícios" visível.
- Saudação inicial: "Olá! Sou a Vera, assistente do Vetor. O que você quer
  entender sobre suas finanças?"
- Sugestões clicáveis: Mostrar minhas contas; Consultar meus saldos; Ver
  minhas últimas transações; Quanto gastei com alimentação?; Resumir minhas
  movimentações. As sugestões devem enviar pedidos de verdade.
- Campo de mensagem fixo, botão de envio, carregamento, erros compreensíveis
  e histórico. Enter envia; Shift+Enter quebra a linha. Respostas podem
  incluir cartões, tabelas e gráficos simples dentro da conversa.

## O que a interface deve fazer

1. Listar contas, tipos e moedas.
2. Mostrar saldo atual e disponível por conta.
3. Separar dinheiro disponível, dívidas e limites.
4. Listar transações por período e conta.
5. Mostrar as cinco transações mais recentes.
6. Resumir movimentações por categoria.
7. Responder apenas com base em dados disponíveis.
8. Iniciar nova conversa e consultar o histórico.

Não incluir pagamentos, transferências, contratação de crédito nem operações
bancárias de escrita.

## Regras dos dados e das respostas

- Preservar USD como recebido, formatado "US$ 110,00". Não converter para
  reais sem conversão explicitamente implementada e declarada.
- Saldo devedor não é dinheiro disponível. Exibir campos ausentes como
  "Não informado".
- Na Plaid, valores positivos de transação são saídas e negativos são entradas.
  Separar transações pendentes das confirmadas nos totais.
- Não tratar toda transferência como consumo. Informar período e quantidade
  de registros analisados.
- Não inventar transações, categorias, recorrências ou conclusões. Perguntas
  sem suporte recebem explicação da limitação e sugestões válidas.
- Não simular atualização em tempo real; não indicar "Conectado" a uma API
  que não foi integrada.

## Etapa 1 (esta entrega): frontend demonstrável

Interface funcional com dados locais fictícios, sem pedir credenciais.
Identificar modo de demonstração e data de referência (25/09/2026). Amostra
pequena e coerente, com cálculos sobre essa mesma amostra:

| Conta de exemplo | Saldo (USD) | Disponível (USD) |
|---|---|---|
| Plaid Checking | 110,00 | 100,00 |
| Plaid Saving | 210,00 | 200,00 |
| Plaid Credit Card | 410,00 de dívida | Não informado |
| Plaid Business Credit Card | 5.020,00 de dívida | 4.980,00 de crédito |

Transações fictícias coerentes com essas contas (15 registros, 15/08/2026 a
24/09/2026, 1 pendente) vivem em `mcp-server/data.json` e são servidas pelo
servidor MCP local `mcp-server/server.py`. Respostas simuladas locais devem
ficar claras como tal.

Nesta execução, o chat foi construído como página estática (`index.html`)
publicada via GitHub Pages em vez de dentro do Lovable, porque publicar no
Lovable exige uma conta Lovable do usuário (passo de conta externa não
executado pelo agente). A especificação acima permanece pronta para colar no
Lovable; o ajustes pós-geração estão no README do repositório.

## Etapa 2 (futura): backend e integração

Separar os dados locais por uma camada de serviços substituível: usuário
pergunta → backend interpreta → consulta a Plaid (`POST /accounts/get`,
`POST /transactions/get`, somente `https://sandbox.plaid.com`) → calcula →
assistente explica → frontend apresenta. Segredos apenas no backend
(`PLAID_CLIENT_ID`, `PLAID_SECRET`, `PLAID_ACCESS_TOKEN` como nomes previstos,
nunca valores no frontend). Sem webhook nesta versão.

## Critérios de aceite

Marca Vetor e chat como foco; desktop e celular utilizáveis; envio por botão e
Enter; sugestões clicáveis e mensagens vazias impedidas; contas, saldos e
transações claros; totais coerentes com os dados usados; perguntas sem
resposta tratadas sem inventar números; carregamento, erro e conjunto vazio
previstos; nova conversa e histórico; modo local distinto de integração
ativa; nenhuma credencial exposta ao navegador; nenhuma operação bancária de
escrita.

Comece pela Etapa 1. Ao entregar a prévia, explique objetivamente o que já
funciona e o que falta para ativar a Etapa 2.
