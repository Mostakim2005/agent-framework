"""Unit tests for opencode-model-selector helpers (stdlib only)."""
import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


probe = load("probe_models")
dedupe = load("dedupe_models")


class TestClassify(unittest.TestCase):
    def test_ok_free_cost_zero(self):
        flat = '{"type":"step_finish","part":{"cost":0}} OK'
        self.assertEqual(probe.classify(flat, 0), "ok-free")

    def test_ok_paid_cost_positive(self):
        flat = '{"type":"step_finish","part":{"cost":0.00063}} OK'
        self.assertEqual(probe.classify(flat, 0), "ok-paid")

    def test_expired_signin_is_auth_fail(self):
        flat = '{"type":"error","error":{"type":"provider.auth","message":"This ChatGPT sign-in has expired or was revoked. Connect again."}}'
        self.assertEqual(probe.classify(flat, 1), "auth-fail")

    def test_401_beats_credit_words(self):
        flat = '{"type":"error","error":{"message":"Authentication Fails (governor)","status":401,"body":"insufficient credit balance"}}'
        self.assertEqual(probe.classify(flat, 1), "auth-fail")

    def test_402_is_needs_balance(self):
        flat = '{"type":"error","error":{"code":402,"message":"This request requires more credits, or fewer max_tokens."}}'
        self.assertEqual(probe.classify(flat, 1), "needs-balance")

    def test_timeout_flag(self):
        self.assertEqual(probe.classify("anything PROBE_TIMEOUT", -99, timed_out=True), "timeout")


class TestIdentityAndPlan(unittest.TestCase):
    def test_identity_strips_provider_and_suffixes(self):
        self.assertEqual(dedupe.identity_key("opencode/hy4-flash-free"), "hy4-flash")
        self.assertEqual(dedupe.identity_key("openrouter/tencent/hy4-flash"), "hy4-flash")
        self.assertEqual(dedupe.identity_key("openrouter/qwen/qwen4-35b-a3b:tee"), "qwen4-35b-a3b")
        self.assertEqual(dedupe.identity_key("openrouter/z-ai/glm-5.3:free"), "glm-5.3")

    def test_plan_prefers_free_and_standard(self):
        catalog = [
            {"providerID": "opencode", "modelID": "hy4-flash-free", "id": "hy4-flash-free"},
            {"providerID": "openrouter", "modelID": "tencent/hy4-flash", "id": "tencent/hy4-flash"},
            {"providerID": "openrouter", "modelID": "qwen/qwen4-35b-a3b", "id": "qwen/qwen4-35b-a3b"},
            {"providerID": "openrouter", "modelID": "qwen/qwen4-35b-a3b:tee", "id": "qwen/qwen4-35b-a3b:tee"},
            {"providerID": "openai", "modelID": "gpt-6-luna", "id": "gpt-6-luna"},
            {"providerID": "openai", "modelID": "gpt-6-luna", "id": "gpt-6-luna-fast"},
        ]
        results = {
            "opencode/hy4-flash-free": {"class": "ok-free", "cost_max": 0},
            "openrouter/tencent/hy4-flash": {"class": "ok-paid", "cost_max": 0.0008},
            "openrouter/qwen/qwen4-35b-a3b": {"class": "ok-paid", "cost_max": 0.00063},
            "openrouter/qwen/qwen4-35b-a3b:tee": {"class": "ok-paid", "cost_max": 0.00092},
            "openai/gpt-6-luna": {"class": "auth-fail", "cost_max": 0},
        }
        keep, hide, keep_entries = dedupe.plan(catalog, results)
        self.assertEqual(keep, {"opencode/hy4-flash-free", "openrouter/qwen/qwen4-35b-a3b"})
        self.assertEqual(len(hide), 4)  # hy4 paid dupe, :tee dupe, openai std+fast
        self.assertEqual(len(keep_entries), 2)

    def test_plan_keep_free_only(self):
        catalog = [
            {"providerID": "opencode", "modelID": "a-free", "id": "a-free"},
            {"providerID": "openrouter", "modelID": "x/b", "id": "x/b"},
        ]
        results = {
            "opencode/a-free": {"class": "ok-free", "cost_max": 0},
            "openrouter/x/b": {"class": "ok-paid", "cost_max": 0.001},
        }
        keep, hide, _ = dedupe.plan(catalog, results, keep_only_free=True)
        self.assertEqual(keep, {"opencode/a-free"})
        self.assertEqual(len(hide), 1)


if __name__ == "__main__":
    unittest.main()
