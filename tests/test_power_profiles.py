"""Unit tests for Windows CPU power profile manager (stdlib unittest)."""

from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "skills" / "power-profiles" / "scripts"))
import power_profiles as pp  # noqa: E402

SAMPLE_LIST = """
Existing Power Schemes (* Active)
-----------------------------------
Power Scheme GUID: 381b4222-f694-41f0-9685-ff5bb260df2e  (Balanced)
Power Scheme GUID: 804b15c3-df30-489b-b92f-1a5c1d8b33cb  (RAG Balanced Embedding (<4 GHz))
Power Scheme GUID: a155d885-af23-4c03-8cc7-c8e5ed705b1b  (RAG Cool Embedding (<4 GHz)) *
"""


class FakePowerCfg:
    def __init__(self) -> None:
        self.active = "a155d885-af23-4c03-8cc7-c8e5ed705b1b"
        self.schemes: dict[str, dict[str, object]] = {
            "381b4222-f694-41f0-9685-ff5bb260df2e": {"name": "Balanced", "freq": 0, "boost": 2},
            "804b15c3-df30-489b-b92f-1a5c1d8b33cb": {
                "name": "RAG Balanced Embedding (<4 GHz)",
                "freq": 3950,
                "boost": 3,
            },
            "a155d885-af23-4c03-8cc7-c8e5ed705b1b": {
                "name": "RAG Cool Embedding (<4 GHz)",
                "freq": 3850,
                "boost": 3,
            },
        }
        self.dup_counter = 0

    def __call__(self, args: list[str]) -> tuple[int, str, str]:
        op = args[0].lower()
        if op == "/list":
            lines = ["Existing Power Schemes (* Active)", "-----------------------------------"]
            for g, info in self.schemes.items():
                star = " *" if g == self.active else ""
                lines.append(f"Power Scheme GUID: {g}  ({info['name']}){star}")
            return 0, "\n".join(lines), ""
        if op == "/qh":
            guid = args[1].lower()
            info = self.schemes[guid]
            setting = args[3].lower()
            val = 0
            if setting == pp.GUID_PROCFREQMAX:
                val = int(info["freq"])  # type: ignore[arg-type]
            elif setting == pp.GUID_PERFBOOSTMODE:
                val = int(info["boost"])  # type: ignore[arg-type]
            return (
                0,
                f"Current AC Power Setting Index: 0x{val:08x}\nCurrent DC Power Setting Index: 0x00000000\n",
                "",
            )
        if op == "/duplicatescheme":
            self.dup_counter += 1
            new_guid = f"aaaaaaaa-bbbb-cccc-dddd-00000000000{self.dup_counter}"
            src = self.schemes[args[1].lower()]
            self.schemes[new_guid] = dict(src)
            return 0, f"Power Scheme GUID: {new_guid}  ({src['name']})", ""
        if op == "/changename":
            self.schemes[args[1].lower()]["name"] = args[2]
            return 0, "", ""
        if op == "/setacvalueindex":
            guid = args[1].lower()
            setting = args[3].lower()
            val = int(args[4])
            if setting == pp.GUID_PROCFREQMAX:
                self.schemes[guid]["freq"] = val
            elif setting == pp.GUID_PERFBOOSTMODE:
                self.schemes[guid]["boost"] = val
            return 0, "", ""
        if op == "/setactive":
            self.active = args[1].lower()
            return 0, "", ""
        return 1, "", f"unsupported: {args}"


class PowerProfileTests(unittest.TestCase):
    def test_parse_list_and_resolve_aliases(self) -> None:
        schemes = pp.parse_powercfg_list(SAMPLE_LIST)
        self.assertEqual(len(schemes), 3)
        self.assertEqual(pp.resolve_scheme(schemes, None)["guid"], "a155d885-af23-4c03-8cc7-c8e5ed705b1b")
        self.assertEqual(pp.resolve_scheme(schemes, "cool")["guid"], "a155d885-af23-4c03-8cc7-c8e5ed705b1b")
        self.assertEqual(pp.resolve_scheme(schemes, "turbo")["guid"], "381b4222-f694-41f0-9685-ff5bb260df2e")
        with self.assertRaises(ValueError):
            pp.resolve_scheme(schemes, "RAG")  # ambiguous between Cool & Balanced

    def test_ensure_is_idempotent_and_creates_4200(self) -> None:
        fake = FakePowerCfg()
        first = pp.ensure_presets(fake)
        self.assertTrue(first["presets"]["perf-4200"]["created"])
        new_guid = first["presets"]["perf-4200"]["guid"]
        self.assertEqual(fake.schemes[new_guid]["freq"], 4200)
        self.assertEqual(fake.schemes[new_guid]["boost"], 3)

        second = pp.ensure_presets(fake)
        self.assertFalse(second["presets"]["perf-4200"]["created"])
        self.assertEqual(second["presets"]["perf-4200"]["guid"], new_guid)

    def test_switch_auto_ensures_and_verifies(self) -> None:
        fake = FakePowerCfg()
        res = pp.switch_profile("4.2", fake)
        self.assertEqual(res["active_guid"], res["guid"])
        self.assertEqual(res["verified"]["ac_max_freq_mhz"], 4200)

        stock_res = pp.switch_profile("stock", fake)
        self.assertEqual(stock_res["active_guid"], "381b4222-f694-41f0-9685-ff5bb260df2e")
        self.assertEqual(stock_res["verified"]["ac_max_freq_mhz"], 0)
        self.assertEqual(stock_res["verified"]["ac_boost_mode"], 2)

    def test_set_cap_guardrails(self) -> None:
        fake = FakePowerCfg()
        with self.assertRaises(ValueError):
            pp.set_freq_cap(1200, "cool", fake)
        res = pp.set_freq_cap(4000, "cool", fake)
        self.assertEqual(res["verified"]["ac_max_freq_mhz"], 4000)


if __name__ == "__main__":
    unittest.main()
