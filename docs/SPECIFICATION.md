# Binchkn (`/bin/chkn`) v2.0 Formal Language & Compiler Specification

> *Within Arenas Scavenged* — a clean-slate, zero-garbage systems-to-scripting language designed from empirical HCI research, formal resource calculi, and silicon physics.

---

## 1. Foundational Research Pillars

| Pillar & Source | Key Finding | Binchkn Mechanism |
| :--- | :--- | :--- |
| **Syntax Ergonomics** (Stefik & Siebert, ACM TOCE 2013) | C-style punctuation performed near random; `repeat` beat `for`/`while`/`foreach`. | `repeat each` / `repeat while`, `when ... do ... end`, word booleans (`and`, `or`, `not`), banned bare `=`. |
| **Natural Structure** (Pane, Ratanamahatana & Myers, 2001) | Most loops avoid index counters; logic favors `when` guards and whole-set ops. | Aggregate/columnar iteration, early-exit `when cond => stmt` guards. |
| **Reference Capabilities** (Clebsch et al., *Pony* 2015) | Deny-capabilities prevent data races statically and allow zero-copy actor sends. | 3-mode capability lattice: `val` (immutable), `mut` (exclusive borrow), `iso` (linear isolated). |
| **Perceus FBIP** (Reinking et al., PLDI 2021) | Precise RC + reuse analysis turns pure updates into in-place slot reuse. | Compile-time slot scavenging + lexical `arena` bump regions (zero tracing GC). |
| **Algebraic Effects** (Leijen, *Koka* 2016/2017) | Row-typed effects unify errors, state, I/O, and async without function coloring. | `using [Net, Store, Clock]` capability rows; `@tail` default lowers to direct C vtables. |
| **Cyclic Graphs** (Yanovski et al., *GhostCell* ICFP 2021) | Separating aliasing from mutation allows cyclic graphs with zero RC overhead. | Branded `topology[T] @G` arenas + `~>` link projection operator. |
| **Content-Addressed ASTs** (Chiusano & Bjarnason, *Unison*) | Hash-addressed ASTs eliminate diamond deps and cache pure proofs. | Hybrid canonical `.bck` text + dual BLAKE3 digests (`impl_hash` + `abi_hash`). |
| **Working Memory & Dual-Sympathy** (Cowan 2001; Green & Petre 1996) | Human working memory holds $4 \pm 1$ chunks; deep nesting hurts both humans and LLMs. | Left-to-right `\|>` / `?>` pipelines, `bck outline` `.bcki` headers, `??` synthesis holes. |

---

## 2. Core Language Semantics (The 8 Axes)

1. **Memory & Layout (`val` / `mut` / `iso` + Perceus + `Columnar`):** Bindings default to deeply immutable `val`. Linear unique ownership uses `iso`; scoped exclusive borrows use `mut`. `Columnar[Schema, N]` projects logical `schema` declarations into 64-byte-aligned SIMD SoA arrays.
2. **Effects & Object-Capability Security:** No ambient authority (`open`, `socket`, `SystemTime`, mutable `static`). Functions omitting `using [...]` are pure and deterministic. Tail-resumptive effects (`@tail`, default) compile to register-passed C vtable pointers callable across `extern "C"` frames and bare-metal `@isr` handlers.
3. **Dimensional Units, Typestates & `narrow` Contracts:** Numeric types carry zero-cost unit algebra (`f32[m / s]`, `i64[aud_cents]`). Lifecycles use `state ... is ... end` + `Type@State`. Contracts (`require`, `ensure`, `invariant`) run on a decidable `QF_LIA` + `KnownBits` solver; dynamic non-linear checks promote once via `narrow(expr) else ...`.
4. **Structured Concurrency:** `par do branch ... end` enforces lexical join/cancellation nurseries; only `iso` and `val` cross branch boundaries. Channels `Chan[T, Cap]` require compile-time capacity bounds.
5. **Deep Modules & Dual-Hash Lenses:** Line-1 `module path exports [...]` declarations, opaque `schema` fields, `@label` named arguments (with `@field` punning), and `schema View := Base pick [a, b]` structural projections. Dual BLAKE3 hashes (`impl_hash` + `abi_hash`) plus `@since(N)` defaults preserve hot-reload plugin compatibility.
6. **Unified `const` Execution:** Pure functions without `using [...]` execute at compile time; no shadow macro DSL.
7. **Inline Verification:** `verify "..."` blocks contain `law ... forall` property/metamorphic checks and `handle ... with` deterministic capability mocks, stripped from release builds and cached by `impl_hash`.
8. **Hardware Quarantine:** Raw pointer/MMIO/FFI operations require `using [UnsafeHw]`, isolating the entire TCB behind one greppable capability.

---

## 3. Lexical & Precedence Rules

- **Distinct Assignment & Comparison:** `:` (type), `:=` (bind immutable/initial), `<-` (mutate), `==`/`!=` (compare). Bare `=` is a **hard lexer error**.
- **Two Bracket Pairs:** `(...)` for grouping/calls; `[...]` for generics, units, capacities, and `using [...]`. No `<...>` generics.
- **Flat 6-Tier Precedence:**
  1. Postfix: `.field`, `~> link`, `(args)`, `[TypeOrUnit]`, `?`
  2. Multiplicative: `*`, `/`, `%`
  3. Additive & Range: `+`, `-`, `..`
  4. Non-associative Comparison: `==`, `!=`, `<`, `<=`, `>`, `>=` (chaining rejected statically)
  5. Booleans: `not`, then unmixed `and` / `or` (mixing requires parentheses)
  6. Pipelines: `|>`, `?>`

---

## 4. Formal `LL(1)` ($k=1$) EBNF Grammar

```ebnf
Module       ::= Attr* ( "module" Path ( "exports" "[" IdentList? "]" )? NL )? ( Attr* TopDecl | Stmt )* EOF ;
TopDecl      ::= ImportDecl | ConstDecl | SchemaDecl | VariantDecl | StateDecl | EffectDecl | FnDecl | VerifyDecl ;
SchemaDecl   ::= "schema" IDENT TypeParams? ( ":=" IDENT "pick" "[" IdentList "]" NL
                 | NL ( Attr* IDENT ":" Type ( ":=" Expr )? NL )* ( "invariant" Expr NL )* "end" NL ) ;
FnDecl       ::= "fn" IDENT TypeParams? ParamList ( "->" Type )? ( "using" "[" TypeList? "]" )? NL
                 ( ( "require" | "ensure" ) Expr NL )* Stmt* "end" NL ;
WhenStmt     ::= "when" Expr ( "=>" InlineAction | "do" NL Stmt* ( "else" "when" Expr "do" NL Stmt* )* ( "else" "do" NL Stmt* )? "end" NL ) ;
NarrowStmt   ::= "narrow" "(" Expr ")" "else" InlineAction ;
TopologyStmt ::= "topology" IDENT "of" Type "do" NL Stmt* "end" NL ;
Arg          ::= ( "@" IDENT ( Expr )? ) | Expr ;
PrimaryExpr  ::= "??" | INT | FLOAT | STR | "true" | "false" | CapMode IDENT | IDENT | "(" Expr ")" ;
```

*(See `prototype/bck_ll1.py` for the executable strict $k=1$ recursive-descent reference parser.)*

---

## 5. Full-Spectrum Execution Profiles

| Tier & `@profile` | Memory Lowering | Runtime & Capability Binding | Domain |
| :--- | :--- | :--- | :--- |
| **Tier 0: `@profile(freestanding)`** | Stack + static arenas + intrusive `topology`; zero heap; `@isr` stack check. | `@tail` vtables + `Mmio[T]` + `using [UnsafeHw]`. | UEFI, OS nanokernels, firmware, drivers. |
| **Tier 1: `@profile(systems)`** | Perceus FBIP + explicit `arena` + 64B SIMD `Columnar[T, N]`. | `using [Net, Store, Clock]` over queue pairs/threads. | Game engines, DSP, databases, compilers. |
| **Tier 2: `@profile(app)`** | Turn-scoped scratch arena + Perceus CoW collections. | Structured `par` nurseries + `pick` UI view lenses. | Desktop, mobile, WebAssembly apps. |
| **Tier 3: `@profile(script)`** | Optional `module`; script-lifetime arena; instant cached launch. | `main` signature auto-derives CLI flags, `--help`, & OCap sandbox. | Single-file `.bck` scripts, automation, ETL. |

---

## 6. Agent-Native Tooling (`bck`)

- **`bck outline`** emits compact `.bcki` contract headers (measured 47.4% read-token reduction on compact modules; up to ~75–85% on body-heavy modules).
- **`bck check --hole-json`** inspects `??` typed synthesis holes and returns expected type, active `using` caps, and proven `require`/`narrow` bounds.
- **`bck check --agent-diag`** emits sub-40-token JSONL fix diagnostics.
- **`bck fmt --heal`** auto-heals C-family habits (`let x = 5` $\rightarrow$ `let x := 5`, `&&`/`||` $\rightarrow$ `and`/`or`) while rejecting ambiguous bare `x = 5`.
- **`bck patch <module.symbol>`** replaces a single content-addressed AST symbol atomically without line-number drift.
