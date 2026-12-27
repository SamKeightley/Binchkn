#!/usr/bin/env python3
"""Binchkn (/bin/chkn) v2.0 reference strict k=1 LL(1) lexer and parser.

Validates every `.bck` file in `rosetta/` plus negative error-proofing tests
(bare '=', mixed 'and'/'or', and chained '<' comparisons). Zero external deps.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

KEYWORDS = {
    "module", "exports", "import", "end",
    "schema", "variant", "state", "effect", "const", "pick",
    "topology", "of",
    "fn", "using", "require", "ensure", "invariant", "narrow",
    "let", "var", "arena", "do",
    "when", "is", "else", "match", "case",
    "repeat", "each", "in", "while", "return",
    "par", "branch", "handle", "with",
    "verify", "forall", "law", "check",
    "iso", "mut", "val",
    "and", "or", "not", "true", "false",
}

TOKEN_SPEC = [
    ("COMMENT",   r"#[^\n]*"),
    ("NL",        r"\n"),
    ("WS",        r"[ \t\r]+"),
    ("HOLE",      r"\?\?"),
    ("LINK_PIPE", r"~>"),
    ("PIPE_TRY",  r"\?>"),
    ("PIPE",      r"\|>"),
    ("BIND",      r":="),
    ("MUTATE",    r"<-"),
    ("ARROW",     r"->"),
    ("FATARROW",  r"=>"),
    ("EQ",        r"=="),
    ("NEQ",       r"!="),
    ("LE",        r"<="),
    ("GE",        r">="),
    ("RANGE",     r"\.\."),
    ("BANNED_EQ", r"="),
    ("LT",        r"<"),
    ("GT",        r">"),
    ("COLON",     r":"),
    ("COMMA",     r","),
    ("DOT",       r"\."),
    ("AT",        r"@"),
    ("QMARK",     r"\?"),
    ("PLUS",      r"\+"),
    ("MINUS",     r"-"),
    ("STAR",      r"\*"),
    ("SLASH",     r"/"),
    ("PERCENT",   r"%"),
    ("BAR",       r"\|"),
    ("LPAREN",    r"\("),
    ("RPAREN",    r"\)"),
    ("LBRACK",    r"\["),
    ("RBRACK",    r"\]"),
    ("FLOAT",     r"\d+\.\d+"),
    ("INT",       r"0x[0-9a-fA-F_]+|\d[\d_]*"),
    ("STR",       r'"[^"\n]*"'),
    ("IDENT",     r"[A-Za-z_][A-Za-z0-9_]*"),
]

MASTER_RE = re.compile("|".join(f"(?P<{name}>{pat})" for name, pat in TOKEN_SPEC))


@dataclass
class Tok:
    kind: str
    val: str
    line: int
    col: int


def lex(src: str) -> list[Tok]:
    out: list[Tok] = []
    line = 1
    line_start = 0
    paren_depth = 0
    for m in MASTER_RE.finditer(src):
        kind = m.lastgroup
        val = m.group()
        col = m.start() - line_start + 1
        if kind in ("WS", "COMMENT"):
            continue
        if kind == "NL":
            line += 1
            line_start = m.end()
            if paren_depth == 0 and (not out or out[-1].kind != "NL"):
                out.append(Tok("NL", "\n", line - 1, col))
            continue
        if kind == "BANNED_EQ":
            raise SyntaxError(
                f"Line {line}:{col}: Bare '=' forbidden "
                "(use ':=' bind, '<-' mutate, '==' compare; or run `bck fmt --heal`)"
            )
        if kind in ("LPAREN", "LBRACK"):
            paren_depth += 1
        elif kind in ("RPAREN", "RBRACK"):
            paren_depth -= 1
        if kind == "IDENT" and val in KEYWORDS:
            kind = val.upper()
        out.append(Tok(kind, val, line, col))
    if not out or out[-1].kind != "NL":
        out.append(Tok("NL", "\n", line, 1))
    out.append(Tok("EOF", "", line, 1))
    return out


class BckLL1Parser:
    """Strict k=1 lookahead parser: inspects only self.peek()."""

    def __init__(self, tokens: list[Tok]):
        self.toks = tokens
        self.pos = 0
        self.holes: list[tuple[int, int]] = []

    def peek(self) -> Tok:
        return self.toks[self.pos]

    def advance(self) -> Tok:
        t = self.toks[self.pos]
        self.pos += 1
        return t

    def expect(self, kind: str) -> Tok:
        t = self.peek()
        if t.kind != kind:
            raise SyntaxError(f"Line {t.line}:{t.col}: Expected {kind}, got {t.kind} ({t.val!r})")
        return self.advance()

    def skip_nls(self) -> None:
        while self.peek().kind == "NL":
            self.advance()

    def parse_attrs_opt(self) -> None:
        while self.peek().kind == "AT":
            self.advance()
            self.expect("IDENT")
            if self.peek().kind == "LPAREN":
                self.advance()
                if self.peek().kind != "RPAREN":
                    self.parse_arg()
                    while self.peek().kind == "COMMA":
                        self.advance()
                        self.parse_arg()
                self.expect("RPAREN")
            self.skip_nls()

    def parse_file(self) -> None:
        self.skip_nls()
        self.parse_attrs_opt()
        if self.peek().kind == "MODULE":
            self.advance()
            self.parse_path()
            if self.peek().kind == "EXPORTS":
                self.advance()
                self.expect("LBRACK")
                if self.peek().kind != "RBRACK":
                    self.expect("IDENT")
                    while self.peek().kind == "COMMA":
                        self.advance()
                        self.expect("IDENT")
                self.expect("RBRACK")
            self.expect("NL")
            self.skip_nls()
        while self.peek().kind != "EOF":
            self.parse_attrs_opt()
            if self.peek().kind in ("IMPORT", "CONST", "SCHEMA", "VARIANT", "STATE", "EFFECT", "FN", "VERIFY"):
                self.parse_top_decl()
            else:
                self.parse_stmt()
            self.skip_nls()

    def parse_path(self) -> None:
        self.expect("IDENT")
        while self.peek().kind == "DOT":
            self.advance()
            self.expect("IDENT")

    def parse_top_decl(self) -> None:
        k = self.peek().kind
        if k == "IMPORT":
            self.advance()
            self.parse_path()
            self.expect("NL")
        elif k == "CONST":
            self.advance()
            self.expect("IDENT")
            self.expect("COLON")
            self.parse_type()
            self.expect("BIND")
            self.parse_expr()
            self.expect("NL")
        elif k == "SCHEMA":
            self.parse_schema()
        elif k == "VARIANT":
            self.parse_variant()
        elif k == "STATE":
            self.advance()
            self.expect("IDENT")
            self.expect("IS")
            self.expect("IDENT")
            while self.peek().kind == "BAR":
                self.advance()
                self.expect("IDENT")
            self.expect("END")
            self.expect("NL")
        elif k == "EFFECT":
            self.parse_effect()
        elif k == "FN":
            self.parse_fn()
        elif k == "VERIFY":
            self.advance()
            self.expect("STR")
            self.expect("NL")
            self.parse_block({"END"})
            self.expect("END")
            self.expect("NL")

    def parse_type_params_opt(self) -> None:
        if self.peek().kind == "LBRACK":
            self.advance()
            self.parse_type_param()
            while self.peek().kind == "COMMA":
                self.advance()
                self.parse_type_param()
            self.expect("RBRACK")

    def parse_type_param(self) -> None:
        if self.peek().kind == "AT":
            self.advance()
            self.expect("IDENT")
            return
        self.expect("IDENT")
        if self.peek().kind == "COLON":
            self.advance()
            self.parse_type()

    def parse_schema(self) -> None:
        self.expect("SCHEMA")
        self.expect("IDENT")
        self.parse_type_params_opt()
        if self.peek().kind == "BIND":
            self.advance()
            self.expect("IDENT")
            self.expect("PICK")
            self.expect("LBRACK")
            self.expect("IDENT")
            while self.peek().kind == "COMMA":
                self.advance()
                self.expect("IDENT")
            self.expect("RBRACK")
            self.expect("NL")
            return
        self.expect("NL")
        self.skip_nls()
        while self.peek().kind not in ("END", "INVARIANT"):
            self.parse_attrs_opt()
            self.expect("IDENT")
            self.expect("COLON")
            self.parse_type()
            if self.peek().kind == "BIND":
                self.advance()
                self.parse_expr()
            self.expect("NL")
            self.skip_nls()
        while self.peek().kind == "INVARIANT":
            self.advance()
            self.parse_expr()
            self.expect("NL")
            self.skip_nls()
        self.expect("END")
        self.expect("NL")

    def parse_variant(self) -> None:
        self.expect("VARIANT")
        self.expect("IDENT")
        self.parse_type_params_opt()
        self.expect("NL")
        self.skip_nls()
        while self.peek().kind == "CASE":
            self.advance()
            self.expect("IDENT")
            if self.peek().kind == "LPAREN":
                self.parse_param_list()
            self.expect("NL")
            self.skip_nls()
        self.expect("END")
        self.expect("NL")

    def parse_effect(self) -> None:
        self.expect("EFFECT")
        self.expect("IDENT")
        self.parse_type_params_opt()
        self.expect("NL")
        self.skip_nls()
        while self.peek().kind in ("FN", "AT"):
            self.parse_attrs_opt()
            self.expect("FN")
            self.expect("IDENT")
            self.parse_param_list()
            if self.peek().kind == "ARROW":
                self.advance()
                self.parse_type()
            self.expect("NL")
            self.skip_nls()
        self.expect("END")
        self.expect("NL")

    def parse_param_list(self) -> None:
        self.expect("LPAREN")
        if self.peek().kind != "RPAREN":
            self.parse_param()
            while self.peek().kind == "COMMA":
                self.advance()
                self.parse_param()
        self.expect("RPAREN")

    def parse_param(self) -> None:
        if self.peek().kind == "AT":
            self.advance()
        self.expect("IDENT")
        self.expect("COLON")
        self.parse_type()
        if self.peek().kind == "BIND":
            self.advance()
            self.parse_expr()

    def parse_type(self) -> None:
        if self.peek().kind in ("ISO", "MUT", "VAL"):
            self.advance()
        if self.peek().kind == "TOPOLOGY":
            self.advance()
            self.expect("LBRACK")
            self.parse_type()
            if self.peek().kind == "COMMA":
                self.advance()
                self.parse_type_or_unit_arg()
            self.expect("RBRACK")
            if self.peek().kind == "AT":
                self.advance()
                self.expect("IDENT")
            return
        self.expect("IDENT")
        if self.peek().kind == "AT":
            self.advance()
            self.expect("IDENT")
        if self.peek().kind == "LBRACK":
            self.advance()
            self.parse_type_or_unit_arg()
            while self.peek().kind == "COMMA":
                self.advance()
                self.parse_type_or_unit_arg()
            self.expect("RBRACK")
        if self.peek().kind == "QMARK":
            self.advance()

    def parse_type_or_unit_arg(self) -> None:
        if self.peek().kind == "INT":
            self.advance()
            return
        if self.peek().kind == "AT":
            self.advance()
            self.expect("IDENT")
            return
        self.parse_type()
        while self.peek().kind in ("SLASH", "STAR"):
            self.advance()
            self.expect("IDENT")

    def parse_fn(self) -> None:
        self.expect("FN")
        self.expect("IDENT")
        self.parse_type_params_opt()
        self.parse_param_list()
        if self.peek().kind == "ARROW":
            self.advance()
            self.parse_type()
        if self.peek().kind == "USING":
            self.advance()
            self.expect("LBRACK")
            if self.peek().kind != "RBRACK":
                self.parse_type()
                while self.peek().kind == "COMMA":
                    self.advance()
                    self.parse_type()
            self.expect("RBRACK")
        self.expect("NL")
        self.skip_nls()
        while self.peek().kind in ("REQUIRE", "ENSURE"):
            self.advance()
            self.parse_expr()
            self.expect("NL")
            self.skip_nls()
        self.parse_block({"END"})
        self.expect("END")
        self.expect("NL")

    def parse_block(self, terminators: set[str]) -> None:
        self.skip_nls()
        while self.peek().kind not in terminators:
            self.parse_stmt()
            self.skip_nls()

    def parse_stmt(self) -> None:
        k = self.peek().kind
        if k in ("LET", "VAR"):
            self.advance()
            self.expect("IDENT")
            if self.peek().kind == "COLON":
                self.advance()
                self.parse_type()
            self.expect("BIND")
            self.parse_expr()
            self.expect("NL")
        elif k == "NARROW":
            self.advance()
            self.expect("LPAREN")
            self.parse_expr()
            self.expect("RPAREN")
            self.expect("ELSE")
            self.parse_inline_action()
        elif k in ("TOPOLOGY", "ARENA"):
            self.advance()
            self.expect("IDENT")
            if k == "TOPOLOGY":
                self.expect("OF")
                self.parse_type()
            self.expect("DO")
            self.expect("NL")
            self.parse_block({"END"})
            self.expect("END")
            self.expect("NL")
        elif k == "WHEN":
            self.parse_when()
        elif k == "MATCH":
            self.expect("MATCH")
            self.parse_expr()
            self.expect("NL")
            self.skip_nls()
            while self.peek().kind == "CASE":
                self.advance()
                self.parse_path()
                if self.peek().kind == "LPAREN":
                    self.advance()
                    if self.peek().kind != "RPAREN":
                        self.expect("IDENT")
                        while self.peek().kind == "COMMA":
                            self.advance()
                            self.expect("IDENT")
                    self.expect("RPAREN")
                self.expect("FATARROW")
                if self.peek().kind == "NL":
                    self.advance()
                    self.parse_block({"CASE", "END"})
                else:
                    self.parse_stmt()
                self.skip_nls()
            self.expect("END")
            self.expect("NL")
        elif k == "REPEAT":
            self.advance()
            if self.peek().kind == "EACH":
                self.advance()
                self.expect("IDENT")
                self.expect("IN")
                self.parse_expr()
            elif self.peek().kind == "WHILE":
                self.advance()
                self.parse_expr()
            self.expect("DO")
            self.expect("NL")
            self.parse_block({"END"})
            self.expect("END")
            self.expect("NL")
        elif k == "PAR":
            self.advance()
            self.expect("DO")
            self.expect("NL")
            self.skip_nls()
            while self.peek().kind == "BRANCH":
                self.advance()
                self.expect("IDENT")
                self.expect("BIND")
                self.parse_expr()
                self.expect("NL")
                self.skip_nls()
            self.parse_block({"END"})
            self.expect("END")
            self.expect("NL")
        elif k == "HANDLE":
            self.advance()
            self.expect("DO")
            self.expect("NL")
            self.parse_block({"WITH"})
            self.expect("WITH")
            self.expect("NL")
            self.skip_nls()
            while self.peek().kind == "CASE":
                self.advance()
                self.parse_path()
                if self.peek().kind == "LPAREN":
                    self.advance()
                    if self.peek().kind != "RPAREN":
                        self.expect("IDENT")
                        while self.peek().kind == "COMMA":
                            self.advance()
                            self.expect("IDENT")
                    self.expect("RPAREN")
                self.expect("FATARROW")
                self.parse_expr()
                self.expect("NL")
                self.skip_nls()
            self.expect("END")
            self.expect("NL")
        elif k == "LAW":
            self.advance()
            self.expect("IDENT")
            self.expect("FORALL")
            self.parse_param_list()
            self.expect("DO")
            self.expect("NL")
            self.parse_block({"END"})
            self.expect("END")
            self.expect("NL")
        elif k == "RETURN":
            self.advance()
            if self.peek().kind != "NL":
                self.parse_expr()
            self.expect("NL")
        elif k == "CHECK":
            self.advance()
            self.parse_expr()
            self.expect("NL")
        elif k == "IDENT":
            self.parse_postfix()
            if self.peek().kind == "MUTATE":
                self.advance()
                self.parse_expr()
            elif self.peek().kind in ("PIPE", "PIPE_TRY"):
                while self.peek().kind in ("PIPE", "PIPE_TRY"):
                    self.advance()
                    self.parse_logic()
            self.expect("NL")
        else:
            t = self.peek()
            raise SyntaxError(f"Line {t.line}:{t.col}: Unexpected statement token {t.kind} ({t.val!r})")

    def parse_inline_action(self) -> None:
        if self.peek().kind == "RETURN":
            self.advance()
            if self.peek().kind != "NL":
                self.parse_expr()
            self.expect("NL")
        else:
            self.parse_stmt()

    def parse_when(self) -> None:
        self.expect("WHEN")
        self.parse_expr()
        if self.peek().kind == "FATARROW":
            self.advance()
            self.parse_inline_action()
            return
        self.expect("DO")
        self.expect("NL")
        self.parse_block({"ELSE", "END"})
        while self.peek().kind == "ELSE":
            self.advance()
            if self.peek().kind == "WHEN":
                self.advance()
                self.parse_expr()
                self.expect("DO")
                self.expect("NL")
                self.parse_block({"ELSE", "END"})
            else:
                self.expect("DO")
                self.expect("NL")
                self.parse_block({"END"})
                break
        self.expect("END")
        self.expect("NL")

    def parse_expr(self) -> None:
        self.parse_logic()
        while self.peek().kind in ("PIPE", "PIPE_TRY"):
            self.advance()
            self.parse_logic()

    def parse_logic(self) -> None:
        self.parse_not()
        if self.peek().kind in ("AND", "OR"):
            op = self.peek().kind
            while self.peek().kind == op:
                self.advance()
                self.parse_not()
            if self.peek().kind in ("AND", "OR"):
                t = self.peek()
                raise SyntaxError(f"Line {t.line}:{t.col}: Mixing 'and' with 'or' requires parentheses")

    def parse_not(self) -> None:
        if self.peek().kind == "NOT":
            self.advance()
        self.parse_cmp()

    def parse_cmp(self) -> None:
        self.parse_range()
        if self.peek().kind in ("EQ", "NEQ", "LT", "LE", "GT", "GE"):
            self.advance()
            self.parse_range()
            if self.peek().kind in ("EQ", "NEQ", "LT", "LE", "GT", "GE"):
                t = self.peek()
                raise SyntaxError(f"Line {t.line}:{t.col}: Chained comparisons forbidden; use 'and'")

    def parse_range(self) -> None:
        self.parse_add()
        if self.peek().kind == "RANGE":
            self.advance()
            self.parse_add()

    def parse_add(self) -> None:
        self.parse_mul()
        while self.peek().kind in ("PLUS", "MINUS"):
            self.advance()
            self.parse_mul()

    def parse_mul(self) -> None:
        self.parse_unary()
        while self.peek().kind in ("STAR", "SLASH", "PERCENT"):
            self.advance()
            self.parse_unary()

    def parse_unary(self) -> None:
        if self.peek().kind == "MINUS":
            self.advance()
        self.parse_postfix()

    def parse_postfix(self) -> None:
        self.parse_primary()
        while True:
            k = self.peek().kind
            if k in ("DOT", "LINK_PIPE"):
                self.advance()
                self.expect("IDENT")
            elif k == "LPAREN":
                self.advance()
                if self.peek().kind != "RPAREN":
                    self.parse_arg()
                    while self.peek().kind == "COMMA":
                        self.advance()
                        self.parse_arg()
                self.expect("RPAREN")
            elif k == "LBRACK":
                self.advance()
                self.parse_type_or_unit_arg()
                while self.peek().kind == "COMMA":
                    self.advance()
                    self.parse_type_or_unit_arg()
                self.expect("RBRACK")
            elif k == "QMARK":
                self.advance()
            else:
                break

    def parse_arg(self) -> None:
        if self.peek().kind == "AT":
            self.advance()
            self.expect("IDENT")
            if self.peek().kind in ("COMMA", "RPAREN"):
                return
        self.parse_expr()

    def parse_primary(self) -> None:
        k = self.peek().kind
        if k == "HOLE":
            t = self.advance()
            self.holes.append((t.line, t.col))
        elif k in ("INT", "FLOAT", "STR", "TRUE", "FALSE", "IDENT"):
            self.advance()
        elif k in ("ISO", "MUT", "VAL"):
            self.advance()
            self.expect("IDENT")
        elif k == "LPAREN":
            self.advance()
            self.parse_expr()
            self.expect("RPAREN")
        else:
            t = self.peek()
            raise SyntaxError(f"Line {t.line}:{t.col}: Expected expression, got {t.kind} ({t.val!r})")


def main() -> int:
    rosetta_dir = Path(__file__).resolve().parent.parent / "rosetta"
    bck_files = sorted(rosetta_dir.glob("*.bck"))
    if not bck_files:
        print("No .bck files found in rosetta/", file=sys.stderr)
        return 1

    for path in bck_files:
        src = path.read_text(encoding="utf-8")
        p = BckLL1Parser(lex(src))
        p.parse_file()
        print(f"PASS [LL(1) k=1]: {path.name} (holes={p.holes})")

    neg_tests = [
        ("bare '=' trap", "module t\nfn f()\n let x = 5\nend\n"),
        ("mixed 'and'/'or'", "module t\nfn f(a : bool, b : bool, c : bool) -> bool\n return a and b or c\nend\n"),
        ("chained '<'", "module t\nfn f(a : i32, b : i32, c : i32) -> bool\n return a < b < c\nend\n"),
    ]
    for label, bad_src in neg_tests:
        try:
            BckLL1Parser(lex(bad_src)).parse_file()
            print(f"FAIL (should have rejected): {label}", file=sys.stderr)
            return 1
        except SyntaxError as exc:
            print(f"REJECTED [{label}]: {exc}")

    print(f"All {len(bck_files)} rosetta programs and {len(neg_tests)} negative checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
