#!/usr/bin/env python3
"""Lazy-booting stdio MCP proxy for local ecosystem HTTP MCP servers.

Zero third-party dependencies (Python 3 stdlib only).
Answers `initialize` and `tools/list` from a local cache in milliseconds when the
target app is closed, and wakes the target service via Server Manager (:8790) or
`md_audit.py ensure-obsidian` on the first live `tools/call` / `resources/read`.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

HOME = pathlib.Path.home()
REGISTRY_PATH = HOME / ".local" / "share" / "ecosystem-registry.json"
SECRETS_PATH = HOME / ".local" / "share" / "ecosystem-secrets.json"
DEFAULT_SERVER_MANAGER_URL = "http://127.0.0.1:8790"

SERVER_SPECS: dict[str, dict[str, Any]] = {
    "rag-manager": {
        "registry_service": "ragManager",
        "token_key": "ragManager",
        "default_url": "http://127.0.0.1:27130/mcp",
        "wake_kind": "server-manager",
        "service_id": "reg-ragmanager",
    },
    "obsidian-agent-manager": {
        "registry_service": "obsidianAgentManager",
        "token_key": "obsidianAgentManager",
        "default_url": "http://127.0.0.1:27125/mcp",
        "wake_kind": "obsidian",
        "health_url": "http://127.0.0.1:27125/health",
    },
    "cloud-manager": {
        "registry_service": "cloudManager",
        "token_key": "cloudManager",
        "default_url": "http://127.0.0.1:59432/mcp",
        "wake_kind": "server-manager",
        "service_id": "reg-cloudmanager",
    },
}

DEFAULT_INIT_META: dict[str, Any] = {
    "protocolVersion": "2024-11-05",
    "capabilities": {"tools": {"listChanged": False}},
}

WAKE_ON_METHODS = frozenset({"tools/call", "resources/read", "prompts/get"})


def default_cache_dir() -> pathlib.Path:
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return pathlib.Path(local_app_data) / "ServerManager" / "mcp-tool-cache"
    return HOME / ".cache" / "server-manager" / "mcp-tool-cache"


def read_json_safe(path: pathlib.Path, default: dict[str, Any] | None = None) -> dict[str, Any]:
    if not path.is_file():
        return dict(default or {})
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8")
    if not text.strip():
        return dict(default or {})
    data = json.loads(text)
    return data if isinstance(data, dict) else dict(default or {})


def resolve_server_target(
    server_name: str,
    *,
    registry_path: pathlib.Path = REGISTRY_PATH,
    secrets_path: pathlib.Path = SECRETS_PATH,
) -> dict[str, Any]:
    if server_name not in SERVER_SPECS:
        raise ValueError(f"Unknown ecosystem MCP server: {server_name}")
    spec = dict(SERVER_SPECS[server_name])
    reg = read_json_safe(registry_path)
    sec = read_json_safe(secrets_path)
    services = reg.get("services", {}) or {}
    apps = reg.get("apps", {}) or {}
    tokens = sec.get("tokens", {}) or {}

    svc_cfg = services.get(spec["registry_service"], {}) or {}
    mcp_url = str(svc_cfg.get("mcp") or spec["default_url"])
    token = str(tokens.get(spec["token_key"]) or "")
    sm_url = str((services.get("serverManager") or {}).get("url") or DEFAULT_SERVER_MANAGER_URL)
    sm_token = str(tokens.get("serverManager") or "")
    vault_name = str((apps.get("obsidian") or {}).get("vaultName") or "")

    parsed = urllib.parse.urlparse(mcp_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    return {
        "name": server_name,
        "mcp_url": mcp_url,
        "host": host,
        "port": port,
        "token": token,
        "wake_kind": spec["wake_kind"],
        "service_id": spec.get("service_id", ""),
        "health_url": spec.get("health_url", ""),
        "server_manager_url": sm_url.rstrip("/"),
        "server_manager_token": sm_token,
        "vault_name": vault_name,
    }


def is_tcp_open(host: str, port: int, timeout: float = 0.15) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _find_md_audit_script() -> pathlib.Path | None:
    candidates = [
        pathlib.Path(__file__).resolve().parents[2] / "markdown-organizer" / "scripts" / "md_audit.py",
        HOME / ".agent-framework" / "skills" / "markdown-organizer" / "scripts" / "md_audit.py",
        HOME / ".agent-templates" / "skills" / "markdown-organizer" / "scripts" / "md_audit.py",
        HOME / ".gemini" / "config" / "skills" / "markdown-organizer" / "scripts" / "md_audit.py",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _resolve_python_exe() -> str:
    if sys.executable and "WindowsApps" not in sys.executable and pathlib.Path(sys.executable).is_file():
        return sys.executable
    reg = read_json_safe(REGISTRY_PATH)
    py_cfg = (reg.get("toolchains") or {}).get("python")
    if py_cfg and pathlib.Path(str(py_cfg)).is_file():
        return str(py_cfg)
    return shutil.which("python") or sys.executable


def _hidden_subprocess_kwargs() -> dict[str, Any]:
    """Suppress transient console windows when invoking helper CLIs on Windows."""
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if flags:
            return {"creationflags": flags}
    return {}


def wake_backend(target: dict[str, Any], timeout_seconds: float = 20.0) -> tuple[bool, str]:
    """Ensure the backend HTTP MCP server is listening, waking it externally if stopped."""
    host = str(target["host"])
    port = int(target["port"])
    if is_tcp_open(host, port):
        return True, "already_running"

    wake_kind = target["wake_kind"]
    if wake_kind == "obsidian":
        vault = str(target.get("vault_name") or "")
        try:
            script_dir = str(pathlib.Path(__file__).resolve().parent)
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)
            from ecosystem_common import ensure_obsidian_running

            obs = ensure_obsidian_running(
                vault_name=vault,
                port=port,
                wait_seconds=int(max(5, timeout_seconds)),
            )
            if obs.get("bridge_ready") or is_tcp_open(host, port, timeout=0.3):
                return True, "woke_obsidian"
        except Exception as exc:
            return False, f"ensure-obsidian failed: {exc}"
        if os.name == "nt":
            try:
                os.startfile(f"obsidian://open?vault={urllib.parse.quote(vault)}")  # type: ignore[attr-defined]
            except OSError as exc:
                return False, f"obsidian:// launch failed: {exc}"
    else:
        service_id = str(target["service_id"])
        sm_url = str(target["server_manager_url"])
        sm_tok = str(target.get("server_manager_token") or "")
        started = False
        try:
            headers = {"Authorization": f"Bearer {sm_tok}"} if sm_tok else {}
            req = urllib.request.Request(
                f"{sm_url}/api/v1/services/{service_id}/start",
                data=b"",
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                started = 200 <= resp.status < 300
        except (urllib.error.URLError, TimeoutError, OSError):
            started = False

        if not started:
            sm_cli = shutil.which("server-manager") or str(HOME / ".local" / "bin" / "server-manager.exe")
            if pathlib.Path(sm_cli).is_file():
                try:
                    res = subprocess.run(
                        [sm_cli, "start", service_id, "--json"],
                        capture_output=True,
                        text=True,
                        timeout=8.0,
                        check=False,
                        **_hidden_subprocess_kwargs(),
                    )
                    started = res.returncode == 0
                except (OSError, subprocess.SubprocessError):
                    started = False

        if not started:
            sm_gui = str(HOME / ".local" / "bin" / "ServerManager.exe")
            if pathlib.Path(sm_gui).is_file():
                try:
                    res = subprocess.run(
                        [sm_gui, "--launch-service", service_id],
                        capture_output=True,
                        text=True,
                        timeout=8.0,
                        check=False,
                        **_hidden_subprocess_kwargs(),
                    )
                    started = res.returncode == 0
                except (OSError, subprocess.SubprocessError):
                    started = False

    deadline = time.monotonic() + max(1.0, timeout_seconds)
    while time.monotonic() < deadline:
        if is_tcp_open(host, port, timeout=0.25):
            return True, "woke_service"
        time.sleep(0.25)

    return False, f"{target['name']} did not open {host}:{port} within {timeout_seconds:.0f}s"


def _parse_mcp_http_body(content_type: str, raw: bytes, expected_id: Any = None) -> dict[str, Any] | None:
    text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        return None
    if "text/event-stream" in content_type.lower() or text.startswith("event:") or text.startswith("data:"):
        messages: list[dict[str, Any]] = []
        data_lines: list[str] = []
        for line in text.splitlines():
            if not line.strip():
                if data_lines:
                    payload = "\n".join(data_lines).strip()
                    data_lines.clear()
                    try:
                        parsed = json.loads(payload)
                        if isinstance(parsed, dict):
                            messages.append(parsed)
                    except json.JSONDecodeError:
                        pass
                continue
            if line.startswith("data:"):
                data_lines.append(line[5:].lstrip())
        if data_lines:
            payload = "\n".join(data_lines).strip()
            try:
                parsed = json.loads(payload)
                if isinstance(parsed, dict):
                    messages.append(parsed)
            except json.JSONDecodeError:
                pass
        if expected_id is not None:
            for msg in messages:
                if msg.get("id") == expected_id:
                    return msg
        return messages[-1] if messages else None
    parsed = json.loads(text)
    return parsed if isinstance(parsed, dict) else None


class HttpMcpClient:
    """Thin stdlib client for Streamable HTTP MCP servers with session recovery."""

    def __init__(self, url: str, token: str = "", timeout: float = 60.0) -> None:
        self.url = url
        self.token = token
        self.timeout = timeout
        self.session_id: str | None = None
        self.init_result: dict[str, Any] | None = None

    def _post(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any] | None]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                sid = resp.headers.get("Mcp-Session-Id")
                if sid:
                    self.session_id = sid
                ct = resp.headers.get("Content-Type", "")
                raw = resp.read()
                return resp.status, _parse_mcp_http_body(ct, raw, expected_id=payload.get("id"))
        except urllib.error.HTTPError as exc:
            body = exc.read()
            parsed = _parse_mcp_http_body(exc.headers.get("Content-Type", ""), body, payload.get("id"))
            if exc.code in (400, 404) and self.session_id:
                self.session_id = None
                self.init_result = None
                raise _SessionExpiredError(f"HTTP {exc.code}") from exc
            if parsed is not None:
                return exc.code, parsed
            raise

    def ensure_session(self, init_params: dict[str, Any] | None = None) -> dict[str, Any]:
        if self.init_result is not None:
            return self.init_result
        self.session_id = None
        params = init_params or {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "ecosystem-mcp-proxy", "version": "1.0.0"},
        }
        _, resp = self._post({"jsonrpc": "2.0", "id": "__proxy_init__", "method": "initialize", "params": params})
        if not resp or "result" not in resp:
            raise RuntimeError(f"MCP initialize failed: {resp}")
        self.init_result = resp["result"]
        try:
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception:
            pass
        return self.init_result

    def request(self, payload: dict[str, Any], init_params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.ensure_session(init_params)
        try:
            _, resp = self._post(payload)
        except _SessionExpiredError:
            self.ensure_session(init_params)
            _, resp = self._post(payload)
        if resp is None:
            return {"jsonrpc": "2.0", "id": payload.get("id"), "result": {}}
        return resp


class _SessionExpiredError(RuntimeError):
    pass


def _iter_harness_tool_schema_dirs(server_name: str) -> list[pathlib.Path]:
    dirs: list[pathlib.Path] = []
    try:
        script_dir = str(pathlib.Path(__file__).resolve().parent)
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        from ecosystem_common import load_harness_registry  # type: ignore

        for cfg in load_harness_registry().values():
            cdir = (cfg.get("mcp") or {}).get("tool_schema_cache_dir")
            if isinstance(cdir, pathlib.Path):
                dirs.append(cdir / server_name)
    except Exception:
        pass
    fallback = HOME / ".gemini" / "antigravity" / "mcp" / server_name
    if fallback not in dirs:
        dirs.append(fallback)
    return dirs


def _fallback_harness_tool_schemas(server_name: str) -> list[dict[str, Any]]:
    tools: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for schema_dir in _iter_harness_tool_schema_dirs(server_name):
        if not schema_dir.is_dir():
            continue
        for path in sorted(schema_dir.glob("*.json")):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(raw, dict) or not raw.get("name"):
                continue
            tname = str(raw["name"])
            if tname in seen_names:
                continue
            seen_names.add(tname)
            entry: dict[str, Any] = {
                "name": tname,
                "description": raw.get("description", ""),
            }
            if "inputSchema" in raw:
                entry["inputSchema"] = raw["inputSchema"]
            elif "parameters" in raw:
                entry["inputSchema"] = raw["parameters"]
            else:
                entry["inputSchema"] = {"type": "object", "properties": {}}
            tools.append(entry)
    return tools


def _fallback_antigravity_tools(server_name: str) -> list[dict[str, Any]]:
    return _fallback_harness_tool_schemas(server_name)


def load_cached_manifest(server_name: str, cache_dir: pathlib.Path) -> dict[str, Any]:
    cache_path = cache_dir / f"{server_name}.json"
    data = read_json_safe(cache_path)
    if data:
        return data
    tools = _fallback_harness_tool_schemas(server_name)
    return {
        "initialize": {
            **DEFAULT_INIT_META,
            "serverInfo": {"name": server_name, "version": "0.1.0"},
        },
        "tools": tools,
        "resources": [],
        "prompts": [],
    }


def save_cached_manifest(server_name: str, cache_dir: pathlib.Path, manifest: dict[str, Any]) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / f"{server_name}.json"
    cache_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def refresh_manifest_from_live(
    server_name: str,
    http_client: HttpMcpClient,
    cache_dir: pathlib.Path,
    init_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    init_res = http_client.ensure_session(init_params)
    manifest: dict[str, Any] = {
        "initialize": init_res,
        "tools": [],
        "resources": [],
        "prompts": [],
    }
    tools_resp = http_client.request(
        {"jsonrpc": "2.0", "id": "__proxy_tools__", "method": "tools/list", "params": {}},
        init_params,
    )
    if "result" in tools_resp and isinstance(tools_resp["result"], dict):
        manifest["tools"] = tools_resp["result"].get("tools", [])

    caps = init_res.get("capabilities", {}) if isinstance(init_res, dict) else {}
    if isinstance(caps, dict) and caps.get("resources") is not None:
        try:
            res_resp = http_client.request(
                {"jsonrpc": "2.0", "id": "__proxy_res__", "method": "resources/list", "params": {}},
                init_params,
            )
            if "result" in res_resp and isinstance(res_resp["result"], dict):
                manifest["resources"] = res_resp["result"].get("resources", [])
        except Exception:
            pass
    if isinstance(caps, dict) and caps.get("prompts") is not None:
        try:
            prm_resp = http_client.request(
                {"jsonrpc": "2.0", "id": "__proxy_prm__", "method": "prompts/list", "params": {}},
                init_params,
            )
            if "result" in prm_resp and isinstance(prm_resp["result"], dict):
                manifest["prompts"] = prm_resp["result"].get("prompts", [])
        except Exception:
            pass

    save_cached_manifest(server_name, cache_dir, manifest)
    return manifest


def _log_wake_event(server_name: str, msg: dict[str, Any], reason: str) -> None:
    """Append a one-line audit record when an MCP action wakes a stopped backend."""
    try:
        log_dir = default_cache_dir().parent / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        method = str(msg.get("method") or "")
        params = msg.get("params")
        tool_name = params.get("name") if isinstance(params, dict) else None
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        detail = f" tool={tool_name}" if tool_name else ""
        with (log_dir / "mcp-proxy.log").open("a", encoding="utf-8") as fh:
            fh.write(f"[{stamp}] server={server_name} method={method}{detail} result={reason}\n")
    except OSError:
        pass


class LazyMcpProxy:
    """Routes lightweight MCP lifecycle/listing via cache and wakes backend on demand."""

    def __init__(
        self,
        target: dict[str, Any],
        *,
        cache_dir: pathlib.Path,
        wake_timeout: float = 20.0,
        http_client: HttpMcpClient | None = None,
        wake_fn: Any = None,
        tcp_probe_fn: Any = None,
    ) -> None:
        self.target = target
        self.server_name = str(target["name"])
        self.cache_dir = cache_dir
        self.wake_timeout = wake_timeout
        self.http_client = http_client or HttpMcpClient(
            str(target["mcp_url"]),
            token=str(target.get("token") or ""),
        )
        self._wake_fn = wake_fn or wake_backend
        self._tcp_probe = tcp_probe_fn or (lambda: is_tcp_open(str(target["host"]), int(target["port"])))
        self.client_init_params: dict[str, Any] | None = None
        self.manifest = load_cached_manifest(self.server_name, self.cache_dir)

    def _error_response(self, req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": code, "message": message},
        }

    def _ensure_live_and_refresh(self, *, wake_if_closed: bool) -> tuple[bool, str]:
        if not self._tcp_probe():
            if not wake_if_closed:
                return False, "offline"
            ok, reason = self._wake_fn(self.target, self.wake_timeout)
            if not ok:
                return False, reason
        try:
            self.http_client.ensure_session(self.client_init_params)
            return True, "online"
        except Exception as exc:
            return False, str(exc)

    def handle_message(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method")
        req_id = msg.get("id")
        is_notification = "id" not in msg or req_id is None

        if method == "notifications/initialized" or (is_notification and str(method).startswith("notifications/")):
            return None

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "initialize":
            params = msg.get("params")
            if isinstance(params, dict):
                self.client_init_params = params
            if self._tcp_probe():
                try:
                    self.manifest = refresh_manifest_from_live(
                        self.server_name,
                        self.http_client,
                        self.cache_dir,
                        self.client_init_params,
                    )
                except Exception:
                    pass
            init_meta = dict(self.manifest.get("initialize") or DEFAULT_INIT_META)
            if isinstance(params, dict) and params.get("protocolVersion"):
                init_meta["protocolVersion"] = params["protocolVersion"]
            return {"jsonrpc": "2.0", "id": req_id, "result": init_meta}

        if method in ("tools/list", "resources/list", "prompts/list"):
            if self._tcp_probe():
                try:
                    self.manifest = refresh_manifest_from_live(
                        self.server_name,
                        self.http_client,
                        self.cache_dir,
                        self.client_init_params,
                    )
                except Exception:
                    pass
            key = method.split("/", 1)[0]
            items = self.manifest.get(key, [])
            return {"jsonrpc": "2.0", "id": req_id, "result": {key: items}}

        if method == "resources/templates/list":
            if self._tcp_probe():
                ok, _ = self._ensure_live_and_refresh(wake_if_closed=False)
                if ok:
                    try:
                        return self.http_client.request(msg, self.client_init_params)
                    except Exception:
                        pass
            return {"jsonrpc": "2.0", "id": req_id, "result": {"resourceTemplates": []}}

        if method not in WAKE_ON_METHODS:
            if self._tcp_probe():
                ok, _ = self._ensure_live_and_refresh(wake_if_closed=False)
                if ok:
                    try:
                        resp = self.http_client.request(msg, self.client_init_params)
                        if "id" in msg and "id" not in resp:
                            resp["id"] = req_id
                        return None if is_notification else resp
                    except Exception:
                        pass
            if is_notification:
                return None
            if method == "logging/setLevel":
                return {"jsonrpc": "2.0", "id": req_id, "result": {}}
            if method == "roots/list":
                return {"jsonrpc": "2.0", "id": req_id, "result": {"roots": []}}
            if method == "completion/complete":
                return {"jsonrpc": "2.0", "id": req_id, "result": {"completion": {"values": [], "hasMore": False}}}
            return self._error_response(
                req_id,
                -32601,
                f"Method {method} is unavailable while {self.server_name} is offline",
            )

        # Only explicit live actions (`tools/call`, `resources/read`, `prompts/get`) wake the backend.
        was_offline = not self._tcp_probe()
        ok, reason = self._ensure_live_and_refresh(wake_if_closed=True)
        if was_offline:
            _log_wake_event(self.server_name, msg, "ok" if ok else f"failed:{reason}")
        if not ok:
            if is_notification:
                return None
            return self._error_response(
                req_id,
                -32000,
                f"Failed to start or connect to {self.server_name} ({self.target['mcp_url']}): {reason}",
            )

        try:
            resp = self.http_client.request(msg, self.client_init_params)
            if "id" in msg and "id" not in resp:
                resp["id"] = req_id
            return None if is_notification else resp
        except Exception as exc:
            if is_notification:
                return None
            return self._error_response(
                req_id,
                -32000,
                f"Proxy request to {self.server_name} failed: {exc}",
            )


def _read_stdio_message(stream: Any, detected_framing: list[str | None]) -> dict[str, Any] | None:
    while True:
        line = stream.readline()
        if not line:
            return None
        stripped = line.strip()
        if not stripped:
            continue
        lower = stripped.lower()
        if lower.startswith(b"content-length:"):
            detected_framing[0] = "lsp"
            try:
                length = int(stripped.split(b":", 1)[1].strip())
            except ValueError as exc:
                raise ValueError(f"Invalid Content-Length header: {stripped!r}") from exc
            while True:
                hdr = stream.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            body = stream.read(length)
            return json.loads(body.decode("utf-8"))
        if detected_framing[0] is None:
            detected_framing[0] = "jsonl"
        return json.loads(stripped.decode("utf-8"))


def _write_stdio_message(stream: Any, msg: dict[str, Any], framing: str | None) -> None:
    raw = json.dumps(msg, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if framing == "lsp":
        header = f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii")
        stream.write(header + raw)
    else:
        stream.write(raw + b"\n")
    stream.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description="Lazy-booting stdio MCP proxy for local ecosystem servers.")
    parser.add_argument("--server", required=True, choices=sorted(SERVER_SPECS), help="Ecosystem MCP server name")
    parser.add_argument("--cache-dir", type=pathlib.Path, default=default_cache_dir(), help="Manifest cache directory")
    parser.add_argument("--timeout", type=float, default=20.0, help="Backend wake timeout in seconds")
    parser.add_argument("--seed-cache", action="store_true", help="Wake if needed, fetch live manifest to cache, and exit")
    args = parser.parse_args()

    target = resolve_server_target(args.server)
    if args.seed_cache:
        ok, reason = wake_backend(target, timeout_seconds=args.timeout)
        if not ok:
            sys.stderr.write(f"Failed to wake {args.server}: {reason}\n")
            return 1
        client = HttpMcpClient(str(target["mcp_url"]), token=str(target.get("token") or ""))
        manifest = refresh_manifest_from_live(args.server, client, args.cache_dir)
        sys.stdout.write(
            json.dumps(
                {
                    "server": args.server,
                    "cache_file": str(args.cache_dir / f"{args.server}.json"),
                    "tools": len(manifest.get("tools", [])),
                },
                indent=2,
            )
            + "\n"
        )
        return 0

    proxy = LazyMcpProxy(target, cache_dir=args.cache_dir, wake_timeout=args.timeout)
    framing: list[str | None] = [None]
    stdin_buf = sys.stdin.buffer
    stdout_buf = sys.stdout.buffer

    while True:
        try:
            msg = _read_stdio_message(stdin_buf, framing)
        except Exception as exc:
            sys.stderr.write(f"[ecosystem-mcp-proxy:{args.server}] read error: {exc}\n")
            break
        if msg is None:
            break
        resp = proxy.handle_message(msg)
        if resp is not None:
            _write_stdio_message(stdout_buf, resp, framing[0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
