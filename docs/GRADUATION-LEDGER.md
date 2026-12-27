# Binchkn (`/bin/chkn`) Graduation Ledger

> Empirical scorecard tracking mechanisms tested inside the standalone Binchkn lab before any future RFC crossover into Dekker.

## Measured Baselines (Prototype v2.0)

| Workload | Binchkn (`.bck`) | Comparative Baseline | Observed Result |
| :--- | :--- | :--- | :--- |
| **CLI Log-Filter & Atomic-Write Script** | **115 subword tokens** (7 LOC) | Python `argparse`: 203 · Rust `clap`: 222 | **-43.3% vs Python**, **-48.2% vs Rust**, + automatic OCap path sandboxing |
| **Binary Wire Parser (`wire.packet`)** | **364 subword tokens** (13-line body) | Silex v1: 391 tokens (23-line body) | **-6.9% tokens**, **-43% body lines** via `=>` guards, `narrow`, & `@field` punning |
| **Module Context Read (`media.surface`)** | **151 subword tokens** (`.bcki` outline) | Full module source: 287 tokens | **-47.4% read tokens** on compact module |
| **Parser Verification (`prototype/bck_ll1.py`)** | **7/7 `.bck` Rosetta files PASS** | Strict $k=1$ lookahead (`LL(1)`) | Bare `=`, mixed `and`/`or`, and chained `<` rejected statically |

## Candidate Mechanisms for Future Evaluation

| Mechanism | Status | Evidence Needed Before Any Dekker RFC |
| :--- | :--- | :--- |
| **Ghost-Token `topology[T] @G` + `~>`** | Prototyping | Codegen benchmark confirming zero RC/bounds overhead vs. raw index arrays |
| **`narrow(...)` Non-Linear Fact Promotion** | Prototyping | Solver latency benchmark ($< 1\text{ ms}$/fn) + zero false-positive proof audit |
| **`??` Typed Synthesis Holes (`--hole-json`)** | Prototyping | First-try agent compile-rate A/B trial |
| **`bck outline` (`.bcki` contract projection)** | Prototyping | Multi-file repo context-burn reduction trial |
| **`@profile(script)` OCap CLI Derivation** | Prototyping | End-to-end UX & sandbox escape negative tests |
| **`@since(N)` + `pick` Dual-Hash Lenses** | Prototyping | Hot-reload plugin ABI compatibility test suite |
