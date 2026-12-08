"""Testes do servidor MCP local (stdio, JSON-RPC).

Executar na raiz do repositorio:
    python3 -m unittest discover -s tests -v

Os testes sobem o servidor como subprocesso, fazem o handshake MCP
(initialize + notifications/initialized), listam as ferramentas e chamam
cada uma, reconferindo os totais de forma independente a partir de
data.json (nunca confiando apenas na saida do servidor).
"""

import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "mcp-server", "server.py")
DATA = json.load(open(os.path.join(ROOT, "mcp-server", "data.json"), encoding="utf-8"))


class McpClient:
    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, SERVER],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        self._id = 0

    def call(self, method, params=None):
        self._id += 1
        request = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            request["params"] = params
        self.proc.stdin.write(json.dumps(request) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise AssertionError(f"servidor encerrou sem responder a {method}")
        return json.loads(line)

    def notify(self, method):
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method}) + "\n")
        self.proc.stdin.flush()

    def tool(self, name, arguments=None):
        response = self.call("tools/call", {"name": name, "arguments": arguments or {}})
        result = response["result"]
        self.assert_result = result
        return result.get("structuredContent", {}), result.get("isError", False)

    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=10)


class TestMcpServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = McpClient()
        init = cls.client.call(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "unittest", "version": "1.0.0"},
            },
        )
        cls.init = init["result"]
        cls.client.notify("notifications/initialized")

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def test_initialize(self):
        self.assertEqual(self.init["protocolVersion"], "2024-11-05")
        self.assertEqual(self.init["serverInfo"]["name"], "dio-bradesco-banco-ficticio-mcp")

    def test_tools_list(self):
        response = self.client.call("tools/list")
        names = {tool["name"] for tool in response["result"]["tools"]}
        self.assertEqual(
            names,
            {
                "list_accounts",
                "get_recent_transactions",
                "spending_by_category",
                "summarize_movements",
            },
        )

    def test_list_accounts_separates_money_and_debt(self):
        payload, is_error = self.client.tool("list_accounts")
        self.assertFalse(is_error)
        money = [a for a in payload["accounts"] if a["kind"] == "money"]
        debts = [a for a in payload["accounts"] if a["kind"] == "debt"]
        self.assertEqual(len(money), 2)
        self.assertEqual(len(debts), 2)
        # Totais reconferidos independentemente:
        expected_money = sum(
            a["balance_available_usd"] or 0 for a in DATA["accounts"] if a["kind"] == "money"
        )
        expected_debt = sum(
            a["balance_current_usd"] or 0 for a in DATA["accounts"] if a["kind"] == "debt"
        )
        self.assertAlmostEqual(payload["totals_usd"]["available_money_of_money_accounts"], expected_money)
        self.assertAlmostEqual(payload["totals_usd"]["total_debt_of_credit_accounts"], expected_debt)

    def test_recent_transactions_order_and_limit(self):
        payload, is_error = self.client.tool("get_recent_transactions", {"limit": 5})
        self.assertFalse(is_error)
        txs = payload["transactions"]
        self.assertEqual(len(txs), 5)
        dates = [tx["date"] for tx in txs]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertEqual(txs[0]["date"], "2026-09-24")

    def test_spending_by_category_food_total_recomputed(self):
        payload, is_error = self.client.tool("spending_by_category")
        self.assertFalse(is_error)
        expected_food = round(
            sum(
                tx["amount_usd"]
                for tx in DATA["transactions"]
                if tx["category"] == "FOOD_AND_DRINK" and not tx["pending"] and tx["amount_usd"] > 0
            ),
            2,
        )
        food = next(c for c in payload["categories"] if c["category"] == "FOOD_AND_DRINK")
        self.assertAlmostEqual(food["out_usd"], expected_food)
        # Pendente separada (tx-12, transporte, nao entra no total confirmado):
        self.assertEqual(payload["pending_separated"]["pending_count"], 1)

    def test_summarize_movements_totals_recomputed(self):
        payload, is_error = self.client.tool("summarize_movements")
        self.assertFalse(is_error)
        confirmed = [tx for tx in DATA["transactions"] if not tx["pending"]]
        expected_in = round(sum(abs(tx["amount_usd"]) for tx in confirmed if tx["amount_usd"] < 0), 2)
        expected_out = round(sum(tx["amount_usd"] for tx in confirmed if tx["amount_usd"] > 0), 2)
        self.assertAlmostEqual(payload["confirmed_in_usd"], expected_in)
        self.assertAlmostEqual(payload["confirmed_out_usd"], expected_out)
        self.assertEqual(payload["pending_count"], 1)

    def test_filter_by_account_and_period(self):
        payload, _ = self.client.tool(
            "get_recent_transactions",
            {"limit": 50, "account_id": "acc-checking", "from_date": "2026-09-01"},
        )
        txs = payload["transactions"]
        self.assertTrue(txs)
        self.assertTrue(all(tx["account"] == "Plaid Checking" for tx in txs))
        self.assertTrue(all(tx["date"] >= "2026-09-01" for tx in txs))

    def test_unknown_tool_is_error(self):
        _, is_error = self.client.tool("ferramenta_que_nao_existe")
        self.assertTrue(is_error)


if __name__ == "__main__":
    unittest.main()
