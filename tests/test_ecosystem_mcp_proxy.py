"""Unit tests for the lazy stdio MCP proxy (stdlib unittest)."""

from __future__ import annotations

import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "skills" / "ecosystem" / "scripts"))
import ecosystem_mcp_proxy as proxy_mod  # noqa: E402


class FakeHttpClient:
    def __init__(self, online_ref: dict[str, bool]) -> None:
        self.online_ref = online_ref
        self.calls: list[dict[str, object]] = []
        self.init_calls = 0

    def ensure_session(self, init_params: dict[str, object] | None = None) -> dict[str, object]:
        if not self.online_ref["online"]:
            raise RuntimeError("offline")
        self.init_calls += 1
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "rag-manager", "version": "0.1.0"},
        }

    def request(self, payload: dict[str, object], init_params: dict[str, object] | None = None) -> dict[str, object]:
        method = payload.get("method")
        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": payload.get("id"),
                "result": {
                    "tools": [
                        {
                            "name": "rag_health",
                            "description": "Check health",
                            "inputSchema": {"type": "object", "properties": {}},
                        }
                    ]
                },
            }
        self.calls.append(payload)
        return {
            "jsonrpc": "2.0",
            "id": payload.get("id"),
            "result": {"content": [{"type": "text", "text": "ok"}]},
        }


class LazyMcpProxyTests(unittest.TestCase):
    def test_cached_tools_list_does_not_wake_when_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = pathlib.Path(tmp)
            proxy_mod.save_cached_manifest(
                "rag-manager",
                cache_dir,
                {
                    "initialize": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {"listChanged": False}},
                        "serverInfo": {"name": "rag-manager", "version": "0.1.0"},
                    },
                    "tools": [{"name": "rag_search", "description": "Search", "inputSchema": {"type": "object"}}],
                    "resources": [],
                    "prompts": [],
                },
            )
            state = {"online": False, "wake_count": 0}

            def wake_fn(target: dict[str, object], timeout: float) -> tuple[bool, str]:
                state["wake_count"] += 1
                state["online"] = True
                return True, "woke"

            http_client = FakeHttpClient(state)
            p = proxy_mod.LazyMcpProxy(
                {"name": "rag-manager", "mcp_url": "http://127.0.0.1:27130/mcp", "host": "127.0.0.1", "port": 27130},
                cache_dir=cache_dir,
                http_client=http_client,  # type: ignore[arg-type]
                wake_fn=wake_fn,
                tcp_probe_fn=lambda: state["online"],
            )

            init_resp = p.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})
            self.assertIsNotNone(init_resp)
            self.assertEqual(init_resp["result"]["protocolVersion"], "2025-03-26")  # type: ignore[index]
            self.assertEqual(state["wake_count"], 0)

            tools_resp = p.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            self.assertIsNotNone(tools_resp)
            self.assertEqual(tools_resp["result"]["tools"][0]["name"], "rag_search")  # type: ignore[index]
            self.assertEqual(state["wake_count"], 0)

            call_resp = p.handle_message(
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "rag_search", "arguments": {"query": "test"}}}
            )
            self.assertIsNotNone(call_resp)
            self.assertEqual(state["wake_count"], 1)
            self.assertEqual(call_resp["result"]["content"][0]["text"], "ok")  # type: ignore[index]

    def test_uncached_tools_list_does_not_wake_when_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = pathlib.Path(tmp)
            state = {"online": False, "wake_count": 0}

            def wake_fn(target: dict[str, object], timeout: float) -> tuple[bool, str]:
                state["wake_count"] += 1
                state["online"] = True
                return True, "woke"

            http_client = FakeHttpClient(state)
            p = proxy_mod.LazyMcpProxy(
                {"name": "rag-manager", "mcp_url": "http://127.0.0.1:27130/mcp", "host": "127.0.0.1", "port": 27130},
                cache_dir=cache_dir,
                http_client=http_client,  # type: ignore[arg-type]
                wake_fn=wake_fn,
                tcp_probe_fn=lambda: state["online"],
            )
            p.manifest = {
                "initialize": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "rag-manager", "version": "0.1.0"},
                },
                "tools": [],
                "resources": [],
                "prompts": [],
            }

            tools_resp = p.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            self.assertIsNotNone(tools_resp)
            self.assertEqual(tools_resp["result"]["tools"], [])  # type: ignore[index]
            self.assertEqual(state["wake_count"], 0)

    def test_hidden_subprocess_kwargs_on_windows(self) -> None:
        kwargs = proxy_mod._hidden_subprocess_kwargs()
        if os.name == "nt":
            self.assertEqual(kwargs.get("creationflags"), getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            self.assertEqual(kwargs, {})

    def test_non_action_methods_do_not_wake_when_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = pathlib.Path(tmp)
            state = {"online": False, "wake_count": 0}

            def wake_fn(target: dict[str, object], timeout: float) -> tuple[bool, str]:
                state["wake_count"] += 1
                state["online"] = True
                return True, "woke"

            p = proxy_mod.LazyMcpProxy(
                {"name": "obsidian-agent-manager", "mcp_url": "http://127.0.0.1:27125/mcp", "host": "127.0.0.1", "port": 27125},
                cache_dir=cache_dir,
                http_client=FakeHttpClient(state),  # type: ignore[arg-type]
                wake_fn=wake_fn,
                tcp_probe_fn=lambda: state["online"],
            )

            for method in ("logging/setLevel", "roots/list", "completion/complete", "custom/ping"):
                resp = p.handle_message({"jsonrpc": "2.0", "id": 10, "method": method, "params": {}})
                self.assertIsNotNone(resp)
            self.assertEqual(state["wake_count"], 0)

    def test_sse_and_stdio_framing_roundtrip(self) -> None:
        sse = b'event: message\ndata: {"jsonrpc":"2.0","id":9,"result":{"ok":true}}\n\n'
        parsed = proxy_mod._parse_mcp_http_body("text/event-stream", sse, expected_id=9)
        self.assertEqual(parsed, {"jsonrpc": "2.0", "id": 9, "result": {"ok": True}})

        buf = io.BytesIO()
        proxy_mod._write_stdio_message(buf, {"jsonrpc": "2.0", "id": 1, "result": {}}, "jsonl")
        framing: list[str | None] = [None]
        buf.seek(0)
        msg = proxy_mod._read_stdio_message(buf, framing)
        self.assertEqual(framing[0], "jsonl")
        self.assertEqual(msg, {"jsonrpc": "2.0", "id": 1, "result": {}})

        lsp_buf = io.BytesIO()
        proxy_mod._write_stdio_message(lsp_buf, {"jsonrpc": "2.0", "id": 2, "result": {}}, "lsp")
        lsp_framing: list[str | None] = [None]
        lsp_buf.seek(0)
        lsp_msg = proxy_mod._read_stdio_message(lsp_buf, lsp_framing)
        self.assertEqual(lsp_framing[0], "lsp")
        self.assertEqual(lsp_msg, {"jsonrpc": "2.0", "id": 2, "result": {}})


if __name__ == "__main__":
    unittest.main()
