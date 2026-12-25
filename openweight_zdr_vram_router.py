# -*- coding: utf-8 -*-
"""
GizliOda v4.3 ve AlpLab Birlesik Urun Cekirdegi (Dalga 2 Sentezi - 28 Kasim 2026)
KURAL-3: Sifir 0x24 bayti (yalnizca USD, EUR, TRY).
Kapali hedef listesi OPENWEIGHT_FORBIDDEN_TARGETS ortam degiskeniyle genisletilir (virgulle ayrilir).
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import math
import os
import threading
import time
import unittest
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class ProviderRoute:
    route_id: str
    display_name: str
    base_url: str
    zdr_guaranteed: bool
    eea_hosted: bool
    tee_attested: bool
    input_usd_per_1m: Decimal
    cached_input_usd_per_1m: Decimal
    output_usd_per_1m: Decimal
    cold_start_penalty_ms: int
    supported_models: Tuple[str, ...]
    non_zdr_exceptions: Tuple[str, ...] = ()
    non_eea_exceptions: Tuple[str, ...] = ()
    monthly_credit_cap_usd: Optional[Decimal] = None


DEFAULT_ROUTES: Tuple[ProviderRoute, ...] = (
    ProviderRoute("groq_zero_usd", "Groq LPU Sifir Maliyet Hatti", "https://api.groq.com/openai/v1", True, False, False, Decimal("0.00"), Decimal("0.00"), Decimal("0.00"), 0, ("openai/gpt-oss-120b", "qwen/qwen3.8-27b")),
    ProviderRoute("kaggle_2xt4_tunnel", "Kaggle 2xT4 32 GB Tuneli", "http://127.0.0.1:8081/v1", True, False, False, Decimal("0.00"), Decimal("0.00"), Decimal("0.00"), 450, ("OpenUncensored/Inkling-2-Mini-Uncensored", "huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF", "0bserverx/Qwen3.8-27B-Heretic-Abliterated-Uncensored-GGUF")),
    ProviderRoute("cloudflare_workers_ai", "Cloudflare Workers AI 10000 Neuron", "https://api.cloudflare.com/client/v4/accounts/workers_ai/v1", True, True, False, Decimal("0.00"), Decimal("0.00"), Decimal("0.00"), 120, ("@cf/meta/llama-3.3-70b-instruct-fp8-fast",)),
    ProviderRoute("lebrel_tdx_ehbp", "Lebrel Intel TDX + Gizli GPU + Proof-of-Edition", "https://attested.lebrel.ai/v1", True, False, True, Decimal("0.33"), Decimal("0.01"), Decimal("1.32"), 90, ("lebrel/deepseek-v4.1-flash-uncensored", "deepseek-v4.1-flash-1017-uncensored")),
    ProviderRoute("heabsy_eea_zdr", "heabsy Slovakya AB Bellek-Ici ZDR", "https://api.heabsy.com/v1", True, True, False, Decimal("0.20"), Decimal("0.06"), Decimal("0.80"), 80, ("glm-5.3-flash-uncensored", "qwen3.8-27b-uncensored-fast", "qwen3.8-27b-uncensored", "qwen3.8-27b-uncensored-thinking", "mimo-v2.6-flash-uncensored", "mimo-v2.6-flash-uncensored-thinking", "cyberheabsy", "deepseek-v4.1-flash-1017-uncensored", "glm-5.3-uncensored"), ("glm-5.3-uncensored",), ("deepseek-v4.1-flash-1017-uncensored", "glm-5.3-uncensored")),
    ProviderRoute("openuncensored_zdr", "OpenUncensored Sifir Komisyon ZDR", "https://api.openuncensored.com/v1", True, False, False, Decimal("0.28"), Decimal("0.007"), Decimal("1.12"), 110, ("deepseek-v4.1-flash-1017-uncensored", "glm-5.3-flash-uncensored", "inkling-2-small-uncensored", "inkling-2-mini-uncensored", "kimi-k3.1-pro-uncensored", "qwen3.8-27b-uncensored-fast", "mimo-v2.6-flash-uncensored")),
    ProviderRoute("modal_l40s_own", "Kisisel Modal L40S 48 GB", "https://alplab--gizlikam-l40s-vllm.modal.run/v1", True, False, False, Decimal("0.18"), Decimal("0.03"), Decimal("0.54"), 2600, ("huihui-ai/Huihui-Qwen3.8-27B-abliterated", "OpenUncensored/Inkling-2-Mini-Uncensored", "cognitivecomputations/Dolphin3.0-R1-Mistral-24B"), (), (), Decimal("29.50")),
    ProviderRoute("openrouter_zdr", "OpenRouter Siki ZDR", "https://openrouter.ai/api/v1", True, False, False, Decimal("0.30"), Decimal("0.15"), Decimal("0.80"), 130, ("cognitivecomputations/dolphin-mistral-24b-venice-edition", "nousresearch/hermes-4-405b", "thedrummer/cydonia-24b-v4.1", "thedrummer/skyfall-36b-v2", "nvidia/nemotron-3-ultra-550b-a55b:free")),
)


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_timeout_sec: float = 30.0) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout_sec = recovery_timeout_sec
        self._lock = threading.Lock()
        self.state = "CLOSED"
        self.failures = 0
        self.opened_at = 0.0

    def allow_request(self, now: Optional[float] = None) -> bool:
        ts = time.monotonic() if now is None else now
        with self._lock:
            if self.state == "CLOSED":
                return True
            if self.state == "OPEN":
                if ts - self.opened_at >= self.recovery_timeout_sec:
                    self.state = "HALF_OPEN"
                    return True
                return False
            return True

    def record_success(self) -> None:
        with self._lock:
            self.failures = 0
            self.state = "CLOSED"

    def record_failure(self, now: Optional[float] = None) -> None:
        ts = time.monotonic() if now is None else now
        with self._lock:
            self.failures += 1
            if self.failures >= self.failure_threshold:
                self.state = "OPEN"
                self.opened_at = ts


class MultiProviderZDRRouter:
    FORBIDDEN_TARGETS = ("agy:ana", ":9301") + tuple(
        item.strip().lower() for item in os.environ.get("OPENWEIGHT_FORBIDDEN_TARGETS", "").split(",") if item.strip()
    )

    def __init__(self, routes: Tuple[ProviderRoute, ...] = DEFAULT_ROUTES) -> None:
        self.routes = {r.route_id: r for r in routes}
        self.breakers = {r.route_id: CircuitBreaker() for r in routes}
        self.warm_prefixes: Dict[Tuple[str, str], float] = {}
        self.modal_monthly_spend_usd = Decimal("0.00")

    def assert_kural8_safe(self, target_hint: str) -> None:
        lowered = target_hint.lower()
        for banned in self.FORBIDDEN_TARGETS:
            if banned in lowered:
                raise PermissionError(f"KURAL-8 ihlali: {banned}")

    def estimate_cost_usd(self, route: ProviderRoute, input_tokens: int, output_tokens: int, cached_ratio: Decimal = Decimal("0.00")) -> Decimal:
        in_tok, out_tok = Decimal(input_tokens), Decimal(output_tokens)
        warm_tokens = (in_tok * cached_ratio).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        fresh_tokens = max(Decimal("0"), in_tok - warm_tokens)
        m = Decimal("1000000")
        return ((fresh_tokens / m) * route.input_usd_per_1m + (warm_tokens / m) * route.cached_input_usd_per_1m + (out_tok / m) * route.output_usd_per_1m).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)

    def select_candidates(self, model_id: str, input_tokens: int = 4096, output_tokens: int = 1024, prefix_hash: Optional[str] = None, require_zdr: bool = True, require_eea: bool = False, require_tee: bool = False, now: Optional[float] = None) -> List[Tuple[Decimal, ProviderRoute]]:
        ts = time.monotonic() if now is None else now
        scored: List[Tuple[Decimal, ProviderRoute]] = []
        for rid, route in self.routes.items():
            if model_id not in route.supported_models or not self.breakers[rid].allow_request(now=ts):
                continue
            if route.monthly_credit_cap_usd is not None and self.modal_monthly_spend_usd >= route.monthly_credit_cap_usd:
                continue
            if require_zdr and (not route.zdr_guaranteed or model_id in route.non_zdr_exceptions):
                continue
            if require_eea and (not route.eea_hosted or model_id in route.non_eea_exceptions):
                continue
            if require_tee and not route.tee_attested:
                continue
            is_warm = prefix_hash is not None and (rid, prefix_hash) in self.warm_prefixes
            est = self.estimate_cost_usd(route, input_tokens, output_tokens, Decimal("0.80") if is_warm else Decimal("0.00"))
            pen = Decimal("0.00") if is_warm else Decimal(route.cold_start_penalty_ms) / Decimal("1000000")
            scored.append((est + pen, route))
        scored.sort(key=lambda it: (it[0], it[1].cold_start_penalty_ms))
        return scored


class VramKvFitPlanner:
    SPECS = {
        "inkling_2_mini_q4": (Decimal("17.60"), Decimal("0.25"), 32768, False, Decimal("0"), Decimal("0")),
        "qwen38_27b_q4": (Decimal("16.60"), Decimal("0.15"), 65536, False, Decimal("0"), Decimal("0")),
        "qwen38_27b_fp8": (Decimal("30.90"), Decimal("0.15"), 65536, False, Decimal("0"), Decimal("0")),
        "deepseek_v41_gsq_iq2": (Decimal("248.84"), Decimal("1.20"), 890, True, Decimal("98.0"), Decimal("260.0")),
    }
    GPUS = {
        "kaggle_2xt4": (Decimal("32.0"), Decimal("30.0"), Decimal("73.0"), Decimal("0.00")),
        "colab_l4": (Decimal("24.0"), Decimal("53.0"), Decimal("112.0"), Decimal("0.80")),
        "modal_l40s": (Decimal("48.0"), Decimal("110.0"), Decimal("1024.0"), Decimal("1.95")),
        "phala_h200_tee": (Decimal("141.0"), Decimal("256.0"), Decimal("1000.0"), Decimal("2.99")),
    }

    @classmethod
    def evaluate_fit(cls, model_key: str, gpu_key: str, context_tokens: int = 32768, kv_q8: bool = False) -> Dict[str, object]:
        w_gb, fix_gb, kv_b, hyb, min_ram, min_ssd = cls.SPECS[model_key]
        vram, ram, disk, hr_usd = cls.GPUS[gpu_key]
        usable = (vram * Decimal("0.90")).quantize(Decimal("0.01"))
        b_tok = Decimal(kv_b) * (Decimal("0.55") if kv_q8 else Decimal("1.00"))
        kv_gb = ((b_tok * Decimal(context_tokens)) / Decimal(1024 ** 3)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        req = (w_gb + fix_gb + kv_gb + Decimal("1.05")).quantize(Decimal("0.01"))
        if req <= usable and w_gb <= disk:
            max_ctx = int(((usable - (w_gb + fix_gb + Decimal("1.05"))) * Decimal(1024 ** 3)) // b_tok)
            return {"status": "TAM_VRAM", "required_vram_gb": str(req), "usable_vram_gb": str(usable), "max_context_tokens": max_ctx, "hourly_usd": str(hr_usd)}
        if hyb and ram >= min_ram and disk >= min_ssd:
            return {"status": "HIBRIT_CPU_SSD_OFFLOAD", "required_vram_gb": str(usable), "usable_vram_gb": str(usable), "max_context_tokens": context_tokens, "hourly_usd": str((hr_usd + Decimal("0.88")).quantize(Decimal("0.01")))}
        return {"status": "SIGMIYOR_API_ONERILIR", "required_vram_gb": str(req), "usable_vram_gb": str(usable), "max_context_tokens": 0, "hourly_usd": str(hr_usd)}


class LebrelProofOfEditionVerifier:
    @staticmethod
    def build_receipt(prompt_text: str, response_text: str, manifest_id: str) -> Dict[str, str]:
        p_h = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()
        r_h = hashlib.sha256(response_text.encode("utf-8")).hexdigest()
        m_h = hashlib.sha256(manifest_id.encode("utf-8")).hexdigest()
        leaf = hashlib.sha256(f"{p_h}:{r_h}:{m_h}".encode("utf-8")).hexdigest()
        return {"prompt_sha256": p_h, "response_sha256": r_h, "manifest_sha256": m_h, "receipt_leaf_sha256": leaf}


class DriveOfflineWeightManifest:
    FORBIDDEN_KEYS = ("api_key", "messages", "conversation", "passphrase", "token", "secret")

    @classmethod
    def create_manifest(cls, model_repo: str, license_spdx: str, shards: List[Dict[str, object]]) -> Dict[str, object]:
        payload = {"schema": "alplab.drive.offline_weights.v1", "model_repo": model_repo, "license_spdx": license_spdx, "weights_only_isolated": True, "shards": shards}
        serialized = json.dumps(payload, sort_keys=True).lower()
        for bad in cls.FORBIDDEN_KEYS:
            if bad in serialized:
                raise ValueError(f"Yasakli alan (#234): {bad}")
        payload["manifest_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        return payload


class AlpLabProductMicroEngines:
    @staticmethod
    def plakakes_guillotine_nest(sheet_w_mm: int, sheet_h_mm: int, kerf_mm: int, parts: List[Tuple[str, int, int, int]]) -> Dict[str, object]:
        placed, cx, cy, sh, used = [], 10, 10, 0, 0
        for label, w, h, qty in parts:
            for idx in range(qty):
                if cx + w + 10 > sheet_w_mm:
                    cx, cy, sh = 10, cy + sh + kerf_mm, 0
                if cy + h + 10 <= sheet_h_mm:
                    placed.append({"label": f"{label}#{idx+1}", "x": cx, "y": cy, "w": w, "h": h})
                    used += w * h
                    cx += w + kerf_mm
                    sh = max(sh, h)
        eff = (Decimal(used * 100) / Decimal(max(1, sheet_w_mm * sheet_h_mm))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return {"placed_count": len(placed), "utilization_pct": str(eff), "minifix_sets": len(placed) * 4}

    @staticmethod
    def alpess_cmr_ncts_eudr_check(gross_kg: Decimal, customs_tax_eur: Decimal, rate: Decimal, lat: Decimal, lon: Decimal) -> Dict[str, object]:
        return {
            "cmr_max_sdr": str((gross_kg * Decimal("8.33")).quantize(Decimal("0.01"))),
            "ncts_p5_guarantee_eur": str((customs_tax_eur * rate).quantize(Decimal("0.01"))),
            "eudr_wgs84_ok": (Decimal("-90") <= lat <= Decimal("90")) and (Decimal("-180") <= lon <= Decimal("180")),
        }


class TestV43Suite(unittest.TestCase):
    def test_zero_0x24(self) -> None:
        with open(__file__, "rb") as fh:
            self.assertNotIn(0x24, fh.read())

    def test_heabsy_and_lebrel_filters(self) -> None:
        r = MultiProviderZDRRouter()
        self.assertEqual(r.select_candidates("glm-5.3-uncensored", require_zdr=True), [])
        self.assertEqual(r.select_candidates("deepseek-v4.1-flash-1017-uncensored", require_zdr=True, require_eea=True), [])
        self.assertEqual(r.select_candidates("glm-5.3-flash-uncensored", require_zdr=True, require_eea=True)[0][1].route_id, "heabsy_eea_zdr")
        self.assertEqual(r.select_candidates("deepseek-v4.1-flash-1017-uncensored", require_zdr=True, require_tee=True)[0][1].route_id, "lebrel_tdx_ehbp")

    def test_vram_and_products(self) -> None:
        self.assertEqual(VramKvFitPlanner.evaluate_fit("inkling_2_mini_q4", "kaggle_2xt4")["status"], "TAM_VRAM")
        self.assertEqual(VramKvFitPlanner.evaluate_fit("deepseek_v41_gsq_iq2", "modal_l40s")["status"], "HIBRIT_CPU_SSD_OFFLOAD")
        m = DriveOfflineWeightManifest.create_manifest("OpenUncensored/Inkling-2-Mini-Uncensored", "Apache-2.0", [{"f": "a.gguf"}])
        self.assertEqual(len(m["manifest_sha256"]), 64)
        self.assertEqual(AlpLabProductMicroEngines.plakakes_guillotine_nest(2800, 2100, 4, [("Yan", 720, 560, 4)])["placed_count"], 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
