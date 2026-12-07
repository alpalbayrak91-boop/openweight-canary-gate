# Contributing to openweight-canary-gate

Thank you for your interest in contributing to `openweight-canary-gate`.

## Design Principles

- **Zero runtime dependencies**: Core modules must run on Python 3 standard library only.
- **Deterministic verification**: All canary checks, VRAM/KV-cache calculations, and receipt verifications must be reproducible and covered by unit tests.
- **Strict warning and optimization hygiene**: Avoid bare `assert` statements for runtime invariants (stripped under `python3 -O`) and close all file handles cleanly so tests pass under `python3 -B -O -W error`.

## Local Development and Testing

Run the full test suite before opening a pull request:

```bash
python3 -B -O -W error openweight_zdr_vram_router.py
python3 -B -O -W error heretic_canary_and_weight_vault.py
python3 -B -O -W error -m unittest discover -s tests -v
```

## Pull Request Guidelines

1. Fork the repository and create a focused branch from `main`.
2. Write failing unit tests first for any bug fix or new feature, then implement the change.
3. Ensure all existing and new tests pass locally with exit code 0.
4. Keep pull requests scoped to one logical change and fill out the pull request template.

## License

By contributing, you agree that your contributions will be licensed under the MIT License in `LICENSE`.
