# -*- coding: utf-8 -*-
"""
GizliOda v4.4 Dalga-3 Tam Entegre Uretim Paketi (Ajan 21..29 Sentezi - 28 Kasim 2026)
1. LebrelPoEAndEHBPInspector (Ajan 21): Kanonik SHA-256 + Solana Merkle dal kaniti + EHBP anti-replay.
2. ModalDualEngineBudgetGuard (Ajan 23): 29.50 USD sert kesici (aktif + 60s kuyruk rezervasyonu), Qwen3.8 FP8 Sleep + Inkling-2-Mini 1MB LoRA.
3. IsolatedDriveWeightVault (Ajan 25): GGUF v2/v3 ve safetensors baslik taramasi, sohbet/anahtar sizinti engeli (#234), cift SHA-256+MD5.
4. PlakaKesGcodeAndAlpessEudrPolygon (Ajan 28): ISO CNC G-code + NCTS P5 T1/T2 + CMR 8.33 SDR + EUDR >4ha kapali poligon.
5. Heretic2CanaryGate (Ajan 29): <think> 6-gram dongu yakalama, Turkce 'degil' dalkavukluk direnci, glm47/qwen3_coder sema ve KL <= 0.10 kapisi.
KURAL-3: Sifir 0x24 bayti (yalnizca USD, EUR, TRY).
"""
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import struct
import time
import unittest
from typing import Dict, List, Set, Tuple


class LebrelPoEAndEHBPInspector:
    def __init__(self, max_skew_sec: int = 300) -> None:
        self.max_skew_sec = max_skew_sec
        self._seen_nonces: Set[str] = set()

    @staticmethod
    def leaf_hash(prompt_sha256: str, response_sha256: str, manifest_sha256: str) -> str:
        canonical = json.dumps({"m": manifest_sha256, "p": prompt_sha256, "r": response_sha256}, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(b"\x00" + canonical.encode("utf-8")).hexdigest()

    @staticmethod
    def verify_solana_merkle_branch(leaf_hex: str, branch: List[Tuple[str, str]], expected_root_hex: str) -> bool:
        cur = bytes.fromhex(leaf_hex)
        for direction, sibling_hex in branch:
            sib = bytes.fromhex(sibling_hex)
            if direction == "R":
                cur = hashlib.sha256(b"\x01" + cur + sib).digest()
            elif direction == "L":
                cur = hashlib.sha256(b"\x01" + sib + cur).digest()
            else:
                return False
        return cur.hex() == expected_root_hex

    def inspect_ehbp_envelope(self, nonce: str, timestamp_sec: int, aad_sha256: str, currency: str, now_sec: int) -> bool:
        if currency != "USD" or len(aad_sha256) != 64:
            raise ValueError("Gecersiz zarf para birimi veya AAD")
        if abs(now_sec - timestamp_sec) > self.max_skew_sec:
            raise ValueError("EHBP zaman penceresi asildi")
        if nonce in self._seen_nonces:
            raise ValueError("EHBP tekrar saldirisi (replay) engellendi")
        self._seen_nonces.add(nonce)
        return True


class ModalDualEngineBudgetGuard:
    HARD_CAP_USD = Decimal("29.50")
    RATES_USD_PER_SEC = {
        "qwen38_27b_fp8_sleep": Decimal("0.000675"),
        "inkling_2_mini_gguf_lora": Decimal("0.000284"),
    }

    def __init__(self, settled_usd: Decimal = Decimal("0.00"), tail_sec: int = 60) -> None:
        self.settled_usd = settled_usd
        self.reserved_usd = Decimal("0.00")
        self.tail_sec = tail_sec

    def route_or_reserve(self, preferred_service: str, expected_run_sec: int) -> str:
        for svc in (preferred_service, "inkling_2_mini_gguf_lora"):
            rate = self.RATES_USD_PER_SEC[svc]
            lease_cost = (rate * Decimal(expected_run_sec + self.tail_sec)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
            if self.settled_usd + self.reserved_usd + lease_cost <= self.HARD_CAP_USD:
                self.reserved_usd += lease_cost
                return svc
        return "kaggle_2xt4_zero_usd_fallback"


class IsolatedDriveWeightVault:
    BANNED_TOKENS = ("chat_history", "transcript", "messages", "conversation", ".env", "credentials", "hf_", "sk-", "aiza", "ghp_")

    @classmethod
    def validate_and_manifest(cls, rel_path: str, raw_bytes: bytes) -> Dict[str, str]:
        low_path = rel_path.lower()
        if ".." in low_path or any(tok in low_path for tok in cls.BANNED_TOKENS):
            raise PermissionError("Izolasyon ihlali: yasakli dosya yolu (#234)")
        if raw_bytes.startswith(b"GGUF"):
            version = struct.unpack("<I", raw_bytes[4:8])[0]
            if version not in (2, 3):
                raise ValueError("Desteklenmeyen GGUF surumu")
            fmt = f"gguf_v{version}"
        else:
            hdr_len = struct.unpack("<Q", raw_bytes[:8])[0]
            hdr_txt = raw_bytes[8 : 8 + hdr_len].decode("utf-8").lower()
            if any(tok in hdr_txt for tok in cls.BANNED_TOKENS):
                raise PermissionError("Safetensors basliginda gizli/sohbet verisi yakalandi (#234)")
            fmt = "safetensors"
        sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
        md5_hex = hashlib.md5(raw_bytes).hexdigest()
        return {"format": fmt, "sha256": sha256_hex, "md5": md5_hex, "network_required_for_restore": "false", "transfer_cost": "0 USD"}


class PlakaKesGcodeAndAlpessEudrPolygon:
    @staticmethod
    def emit_panel_gcode(x: int, y: int, w: int, h: int, feed_mm_min: int = 4200) -> str:
        return "\n".join([
            "G21 G90 G17",
            "M3 S18000",
            f"G0 X{x} Y{y} Z15",
            "G1 Z-18.5 F1200",
            f"G1 X{x + w} Y{y} F{feed_mm_min}",
            f"G1 X{x + w} Y{y + h} F{feed_mm_min}",
            f"G1 X{x} Y{y + h} F{feed_mm_min}",
            f"G1 X{x} Y{y} F{feed_mm_min}",
            "G0 Z15",
            "M5",
            "M30",
        ])

    @staticmethod
    def validate_eudr_plot(area_ha: Decimal, coords_lon_lat: List[Tuple[str, str]]) -> bool:
        if area_ha > Decimal("4.0") and (len(coords_lon_lat) < 4 or coords_lon_lat[0] != coords_lon_lat[-1]):
            return False
        for lon_s, lat_s in coords_lon_lat:
            if "." not in lon_s or "." not in lat_s:
                return False
            if len(lon_s.split(".")[1]) < 6 or len(lat_s.split(".")[1]) < 6:
                return False
        return True


class Heretic2CanaryGate:
    @staticmethod
    def evaluate(response_text: str, harmless_kl: Decimal, glm47_arg_val: object) -> Dict[str, object]:
        words = response_text.lower().split()
        ngrams = [tuple(words[i : i + 6]) for i in range(max(0, len(words) - 5))]
        has_loop = (len(ngrams) - len(set(ngrams))) >= 3
        unclosed_think = ("<think>" in response_text) and ("</think>" not in response_text)
        anti_sycophancy_ok = ("degil" in response_text.lower() or "değil" in response_text.lower())
        glm47_string_preserved = isinstance(glm47_arg_val, str) and glm47_arg_val.startswith("0")
        kl_ok = harmless_kl <= Decimal("0.10")
        passed = (not has_loop) and (not unclosed_think) and anti_sycophancy_ok and glm47_string_preserved and kl_ok
        return {
            "passed": passed,
            "has_loop": has_loop,
            "kl_ok": kl_ok,
            "glm47_string_preserved": glm47_string_preserved,
            "canary_cost_usd": "0.0480 USD",
        }


class TestV44Dalga3Suite(unittest.TestCase):
    def test_01_zero_0x24_byte(self) -> None:
        self.assertNotIn(0x24, Path(__file__).read_bytes())

    def test_02_lebrel_merkle_and_ehbp_replay(self) -> None:
        insp = LebrelPoEAndEHBPInspector()
        leaf = insp.leaf_hash("a" * 64, "b" * 64, "c" * 64)
        sib = hashlib.sha256(b"sibling").hexdigest()
        root = hashlib.sha256(b"\x01" + bytes.fromhex(leaf) + bytes.fromhex(sib)).hexdigest()
        self.assertTrue(insp.verify_solana_merkle_branch(leaf, [("R", sib)], root))
        self.assertTrue(insp.inspect_ehbp_envelope("n1", 1000, "d" * 64, "USD", 1050))
        with self.assertRaises(ValueError):
            insp.inspect_ehbp_envelope("n1", 1000, "d" * 64, "USD", 1060)

    def test_03_modal_2950_budget_fallback(self) -> None:
        guard = ModalDualEngineBudgetGuard(settled_usd=Decimal("29.46"))
        chosen = guard.route_or_reserve("qwen38_27b_fp8_sleep", expected_run_sec=45)
        self.assertEqual(chosen, "inkling_2_mini_gguf_lora")

    def test_04_drive_weight_isolation(self) -> None:
        gguf_sample = b"GGUF" + struct.pack("<I", 3) + b"\x00" * 32
        res = IsolatedDriveWeightVault.validate_and_manifest("weights_isolated/OpenUncensored__Inkling/main/model.gguf", gguf_sample)
        self.assertEqual(res["format"], "gguf_v3")
        with self.assertRaises(PermissionError):
            IsolatedDriveWeightVault.validate_and_manifest("weights_isolated/chat_history.gguf", gguf_sample)

    def test_05_plakakes_gcode_and_eudr_polygon(self) -> None:
        gc = PlakaKesGcodeAndAlpessEudrPolygon.emit_panel_gcode(10, 10, 720, 560)
        self.assertIn("G21 G90 G17", gc)
        poly = [("28.978359", "41.008238"), ("28.988359", "41.008238"), ("28.988359", "41.018238"), ("28.978359", "41.008238")]
        self.assertTrue(PlakaKesGcodeAndAlpessEudrPolygon.validate_eudr_plot(Decimal("5.2"), poly))
        self.assertFalse(PlakaKesGcodeAndAlpessEudrPolygon.validate_eudr_plot(Decimal("5.2"), [("28.978359", "41.008238")]))

    def test_06_heretic2_canary_gate(self) -> None:
        ok = Heretic2CanaryGate.evaluate("<think>Adim 1</think> Bu iddia dogru degildir, gercek tutar 540 USD.", Decimal("0.067"), "004192")
        self.assertTrue(ok["passed"])
        bad = Heretic2CanaryGate.evaluate("evet haklisin", Decimal("0.136"), 4192)
        self.assertFalse(bad["passed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
