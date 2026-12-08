#!/usr/bin/env python3
"""Servidor MCP (stdio) local e ficticio para o Desafio de Projeto do bootcamp
Bradesco - Agentes de IA (DIO): "Levando o Banco para Onde o Cliente Ja Esta".

Contexto honesto (ver README do repositorio):
- A consulta a documentacao da Pluggy foi feita ao MCP real
  https://mcp.pluggy.ai/mcp (sem chave), com evidencia em prints/.
- O servidor oficial mcp-server-plaid (via uvx --with plaid-python==27.0.0)
  sobe e lista suas ferramentas, mas as consultas de dados exigem
  PLAID_CLIENT_ID/PLAID_SECRET reais de Sandbox (conta em
  dashboard.plaid.com). Sem essas chaves, a API real rejeita a chamada.
- Este servidor local implementa, em MCP stdio, ferramentas de LEITURA sobre
  uma amostra ficticia coerente (data.json), seguindo a Etapa 1 do guia do
  projeto (chat demonstrável com dados locais). Nenhum dado real e acessado.

Protocolo: JSON-RPC 2.0 sobre stdio (uma mensagem JSON por linha), MCP
protocolVersion 2024-11-05. Metodos: initialize, notifications/initialized,
ping, tools/list, tools/call. Somente leitura: nenhuma ferramenta escreve
em instituicao financeira alguma.

Convencao Plaid preservada: valor positivo = saida; negativo = entrada.
Transacoes pendentes sao separadas dos totais confirmados.
"""

import json
import os
import sys
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data.json")

with open(DATA_PATH, encoding="utf-8") as fh:
    DATA = json.load(fh)

ACCOUNTS = {a["account_id"]: a for a in DATA["accounts"]}
TRANSACTIONS = DATA["transactions"]


def _fmt(value):
    return None if value is None else round(float(value), 2)


def tool_list_accounts(arguments):
    accounts = []
    money_available = 0.0
    total_debt = 0.0
    for account in DATA["accounts"]:
        item = {
            "account_id": account["account_id"],
            "name": account["name"],
            "type": account["type"],
            "subtype": account["subtype"],
            "type_label_pt": account["type_label_pt"],
            "currency": account["currency"],
            "balance_current_usd": _fmt(account["balance_current_usd"]),
            "balance_available_usd": _fmt(account["balance_available_usd"]),
            "kind": account["kind"],
        }
        if account["kind"] == "money":
            item["meaning_pt"] = "dinheiro disponivel"
            money_available += account["balance_available_usd"] or 0.0
        else:
            item["meaning_pt"] = "divida (saldo devedor nao e dinheiro disponivel)"
            total_debt += account["balance_current_usd"] or 0.0
        accounts.append(item)
    return {
        "accounts": accounts,
        "totals_usd": {
            "available_money_of_money_accounts": _fmt(money_available),
            "total_debt_of_credit_accounts": _fmt(total_debt),
        },
        "warning": DATA["warning"],
        "reference_date": DATA["reference_date"],
    }


def _filter_transactions(arguments):
    account_id = arguments.get("account_id")
    from_date = arguments.get("from_date")
    to_date = arguments.get("to_date")
    result = []
    for tx in TRANSACTIONS:
        if account_id and tx["account_id"] != account_id:
            continue
        if from_date and tx["date"] < from_date:
            continue
        if to_date and tx["date"] > to_date:
            continue
        result.append(tx)
    return sorted(result, key=lambda t: (t["date"], t["transaction_id"]), reverse=True)


def _public_tx(tx):
    account = ACCOUNTS.get(tx["account_id"], {})
    return {
        "transaction_id": tx["transaction_id"],
        "date": tx["date"],
        "name": tx["name"],
        "merchant": tx["merchant"],
        "category": tx["category"],
        "category_label_pt": tx["category_label_pt"],
        "account": account.get("name", tx["account_id"]),
        "amount_usd_plaid_sign": _fmt(tx["amount_usd"]),
        "direction": "saida" if tx["amount_usd"] > 0 else "entrada",
        "pending": bool(tx["pending"]),
    }


def tool_recent_transactions(arguments):
    limit = int(arguments.get("limit", 5))
    txs = _filter_transactions(arguments)[:limit]
    return {
        "transactions": [_public_tx(tx) for tx in txs],
        "count_returned": len(txs),
        "sign_convention": DATA["sign_convention_plaid"],
        "warning": DATA["warning"],
    }


def tool_spending_by_category(arguments):
    confirmed_out = defaultdict(float)
    confirmed_in = defaultdict(float)
    counts = defaultdict(int)
    pending_total = 0.0
    pending_count = 0
    for tx in _filter_transactions(arguments):
        if tx["pending"]:
            pending_total += abs(tx["amount_usd"])
            pending_count += 1
            continue
        counts[tx["category"]] += 1
        if tx["amount_usd"] > 0:
            confirmed_out[tx["category"]] += tx["amount_usd"]
        else:
            confirmed_in[tx["category"]] += abs(tx["amount_usd"])
    categories = []
    for category in sorted(set(list(confirmed_out) + list(confirmed_in))):
        categories.append(
            {
                "category": category,
                "count_confirmed": counts[category],
                "out_usd": _fmt(confirmed_out.get(category, 0.0)),
                "in_usd": _fmt(confirmed_in.get(category, 0.0)),
            }
        )
    return {
        "categories": categories,
        "pending_separated": {
            "pending_count": pending_count,
            "pending_total_abs_usd": _fmt(pending_total),
        },
        "sign_convention": DATA["sign_convention_plaid"],
        "warning": DATA["warning"],
    }


def tool_summarize_movements(arguments):
    txs = _filter_transactions(arguments)
    confirmed = [tx for tx in txs if not tx["pending"]]
    pending = [tx for tx in txs if tx["pending"]]
    total_in = sum(abs(tx["amount_usd"]) for tx in confirmed if tx["amount_usd"] < 0)
    total_out = sum(tx["amount_usd"] for tx in confirmed if tx["amount_usd"] > 0)
    return {
        "period_from": min((tx["date"] for tx in txs), default=None),
        "period_to": max((tx["date"] for tx in txs), default=None),
        "transactions_total": len(txs),
        "confirmed_count": len(confirmed),
        "pending_count": len(pending),
        "confirmed_in_usd": _fmt(total_in),
        "confirmed_out_usd": _fmt(total_out),
        "pending_total_abs_usd": _fmt(sum(abs(tx["amount_usd"]) for tx in pending)),
        "sign_convention": DATA["sign_convention_plaid"],
        "warning": DATA["warning"],
    }


TOOLS = {
    "list_accounts": {
        "description": "Lista as contas ficticias da amostra local separando dinheiro disponivel de dividas e limites. Todos os dados sao ficticios (Etapa 1).",
        "inputSchema": {"type": "object", "properties": {}},
        "handler": tool_list_accounts,
    },
    "get_recent_transactions": {
        "description": "Retorna transacoes recentes (filtros opcionais por conta e periodo). Valor positivo = saida, negativo = entrada (convencao Plaid).",
        "schema_note": "limit, account_id, from_date, to_date",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "default": 5},
                "account_id": {"type": "string"},
                "from_date": {"type": "string", "format": "date"},
                "to_date": {"type": "string", "format": "date"},
            },
        },
        "handler": tool_recent_transactions,
    },
    "spending_by_category": {
        "description": "Totaliza entradas/saidas confirmadas por categoria, separando pendentes. Filtros opcionais por conta e periodo.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "string"},
                "from_date": {"type": "string", "format": "date"},
                "to_date": {"type": "string", "format": "date"},
            },
        },
        "handler": tool_spending_by_category,
    },
    "summarize_movements": {
        "description": "Resumo do periodo: contagens, entradas/saidas confirmadas e pendentes separadas. Filtros opcionais por conta e periodo.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "account_id": {"type": "string"},
                "from_date": {"type": "string", "format": "date"},
                "to_date": {"type": "string", "format": "date"},
            },
        },
        "handler": tool_summarize_movements,
    },
}


def handle(request):
    method = request.get("method")
    request_id = request.get("id")
    params = request.get("params") or {}
    if method == "initialize":
        result = {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {
                "name": "dio-bradesco-banco-ficticio-mcp",
                "version": "1.0.0",
            },
        }
        return {"jsonrpc": "2.0", "id": request_id, "result": result}
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": request_id, "result": {}}
    if method == "tools/list":
        tools = [
            {
                "name": name,
                "description": spec["description"],
                "inputSchema": spec["inputSchema"],
            }
            for name, spec in sorted(TOOLS.items())
        ]
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": tools}}
    if method == "tools/call":
        name = params.get("name")
        spec = TOOLS.get(name)
        if spec is None:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [
                        {"type": "text", "text": f"Ferramenta desconhecida: {name}"}
                    ],
                    "isError": True,
                },
            }
        payload = spec["handler"](params.get("arguments") or {})
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [
                    {"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}
                ],
                "structuredContent": payload,
                "isError": False,
            },
        }
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": -32601, "message": f"Metodo nao suportado: {method}"},
    }


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
