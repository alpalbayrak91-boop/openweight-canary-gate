# openweight-canary-gate

Zero-dependency Python 3 toolkit (MIT License) for deterministic evaluation, VRAM/KV-cache fit planning, and cryptographic receipt verification of open-weight language models.

## Components
- `heretic_canary_and_weight_vault.py`: Deterministic canary checks for reasoning loop detection (`<think>` n-gram repetition), bilingual anti-sycophancy, `glm47` / `qwen3_coder` tool-call schema preservation, harmless KL-divergence gating, Merkle branch receipt verification, and isolated `GGUF` / `safetensors` weight manifest validation.
- `openweight_zdr_vram_router.py`: Architecture-aware VRAM and KV-cache planner (DeltaNet hybrid attention, sliding-window MoE, and CSA2 latent KV) plus circuit-breaker routing across zero-data-retention and free/grant GPU endpoints.

## Run Unit Tests
```bash
python3 -B openweight_zdr_vram_router.py
python3 -B heretic_canary_and_weight_vault.py
```

## Author
Alp Albayrak (ORCID: `0009-0008-9737-4477`)
