# Binchkn (`/bin/chkn`)

> *Within Arenas Scavenged* — a clean-slate, zero-garbage systems-to-scripting language laboratory with strict $O(N)$ `LL(1)` parsing, object-capability effects, compile-time Perceus FBIP slot reuse, and dual-sympathy (human + AI agent) ergonomics.

---

## Identity & Conventions

| Element | Canonical Convention | Role |
| :--- | :--- | :--- |
| **Language Name** | **Binchkn** | Capitalized proper noun in prose. |
| **Wordmark** | **`/bin/chkn`** | Unix `/bin/sh` pun + Brisbane picnic-table apex predator. |
| **CLI Binary** | **`bck`** | Short terminal command. |
| **Source Files** | **`.bck`** (`#!/usr/bin/env bck`) | Unified syntax across bare-metal, systems, apps, and scripts. |
| **Contract Outlines** | **`.bcki`** | Body-free interface projections emitted by `bck outline` for low-token reads. |
| **Workspace / Lock** | **`bck.toml`** / **`bck.lock`** | Pins dual BLAKE3 digests (`impl_hash` + `abi_hash`). |
| **Binary Magic** | **`0x4E4B_4342`** (`"BCKN"` LE) | Pre-verified AST bundle and artifact header. |

## Quarantine Boundary

Binchkn is strictly quarantined as a standalone research repository—zero dependencies on Dekker and zero experimental grammar drift into Dekker branches. Any mechanism that proves measurable gains under real benchmarks may be proposed later via `docs/GRADUATION-LEDGER.md`.

## Repository Layout

```text
.
├── README.md                    # Overview, identity, & CLI quickstart
├── bck.toml                     # Standalone workspace configuration
├── docs/
│   ├── SPECIFICATION.md         # Binchkn v2.0 formal language, grammar & compiler spec
│   └── GRADUATION-LEDGER.md     # Empirical benchmark scorecard for future RFCs
├── prototype/
│   └── bck_ll1.py               # Verified strict k=1 LL(1) lexer, parser & outline tool
└── rosetta/                     # 7 full-spectrum reference programs (bare-metal to CLI)
    ├── 01_verlet_soa.bck
    ├── 02_ingest_pipeline.bck
    ├── 03_escrow_typestate.bck
    ├── 04_wire_parser.bck
    ├── 05_specs_and_mocks.bck
    ├── 06_baremetal_isr.bck
    └── 07_scavenge_logs.bck
```

## Verify the Prototype

Run the zero-dependency Python 3 `LL(1)` verifier against all 7 Rosetta Stone programs:

```bash
python prototype/bck_ll1.py
```

Expected output confirms all 7 `.bck` programs parse cleanly with $k=1$ lookahead and that bare `=`, mixed `and`/`or`, and chained `<` traps are rejected statically.

## Planned `bck` CLI Contract

- `bck check [--agent-diag] [--hole-json] <target>` — Single-pass `LL(1)` parse, capability/typestate check, and `QF_LIA` + `KnownBits` verifier.
- `bck outline <target>` — Emit compact `.bcki` contract headers (47–80% fewer LLM read tokens).
- `bck fmt [--heal] <target>` — Canonical formatting with optional C-family muscle-memory auto-healing.
- `bck patch <module.symbol>` — Replace a single AST-addressed definition atomically.
- `bck verify <target>` — Execute inline `verify` / `law` property-based and metamorphic checks.
- `bck run <script.bck> [-- flags]` / `bck build` — Execute `@profile(script)` OCap CLIs or build native binaries.
