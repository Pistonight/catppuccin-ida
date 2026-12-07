"""
Pseudocode colours: re-tag Hex-Rays output for the catppuccin theme.

Hex-Rays prints pseudocode with only a handful of IDA colour tags and reuses
each one for unrelated things: keywords, numbers and labels share KEYWORD;
member names, operators and brackets share SYMBOL; function names and globals
share DEMNAME; a declaration such as `int v3` is a single span. A theme can
only colour per tag, so we re-tag every printed line so that each
kind of token gets a tag of its own, which theme.css then colours:

    token                    tag          theme property
    keyword (if, return)     KEYWORD      line-fg-keyword
    number, nullptr          DNUM         line-fg-numlit-in-data
    string / char            STRING/CHAR  line-fg-strlit-in-insn / charlit-in-insn
    comment                  REGCMT       line-fg-regular-comment
    variable, member         LOCNAME      line-fg-locvar
    function                 CNAME        line-fg-code-name
    imported function        IMPNAME      line-fg-import-name
    global variable          DNAME        line-fg-regular-data-name
    macro (LODWORD, BYTE1)   MACRO        line-fg-macro
    type                     HIDNAME      line-fg-hidden
    operator (= == + ->)     ASMDIR       line-fg-asm-directive
    delimiter (( ) ; , .)    SYMBOL       line-fg-punctuation
    label (LABEL_12)         ALTOP        line-fg-alt-opnd
    this                     REG          line-fg-register-name
"""

import re
import traceback
from typing import Final, override

import ida_bytes
import ida_funcs
import ida_hexrays
import ida_idaapi
import ida_lines
import ida_nalt
import ida_name
import ida_typeinf
from ida_hexrays import cfunc_t
from ida_lines import (
    COLOR_ADDR_SIZE,
    SCOLOR_ADDR,
    SCOLOR_ESC,
    SCOLOR_INV,
    SCOLOR_OFF,
    SCOLOR_ON,
)  # pyright: ignore[reportUnknownVariableType]

from catppuccin_common.perf import Perf

PERF = Perf()


# Kill switch for debugging
ENABLED = True

# Tags as Hex-Rays emits them
INTAG_KEYWORD = ida_lines.SCOLOR_KEYWORD  # keywords, numbers, labels
INTAG_SYMBOL = ida_lines.SCOLOR_SYMBOL  # operators, delimiters, member names
INTAG_VAR = ida_lines.SCOLOR_LIBNAME  # local variables (and // reg comments)
INTAG_VAR2 = ida_lines.SCOLOR_VOIDOP  # some argument uses
INTAG_STRING = ida_lines.SCOLOR_LOCNAME  # string and char literals
INTAG_COMMENT = ida_lines.SCOLOR_NUMBER  # comments
INTAG_TYPE = ida_lines.SCOLOR_HIDNAME  # casts, function header
INTAG_DECL = ida_lines.SCOLOR_REG  # local variable declarations
INTAG_NAMES = (
    ida_lines.SCOLOR_DEMNAME,  # functions and globals
    ida_lines.SCOLOR_IMPNAME,  # imports
    ida_lines.SCOLOR_CNAME,
    ida_lines.SCOLOR_CODNAME,
    ida_lines.SCOLOR_DNAME,
    ida_lines.SCOLOR_DATNAME,
)

# Tags we print with
OUTTAG_KEYWORD = ida_lines.SCOLOR_KEYWORD
# Not SCOLOR_NUMBER: Hex-Rays prints its comments with that tag (HR_COMMENT)
# and takes a number under it for a comment, which drops the number actions
# (Decimal, Char, Enum, ...) from the context menu.
OUTTAG_NUMBER = ida_lines.SCOLOR_DNUM  # note it's not SCOLOR_NUMBER


OUTTAG_STRING = ida_lines.SCOLOR_STRING
OUTTAG_CHAR = ida_lines.SCOLOR_CHAR
OUTTAG_COMMENT = ida_lines.SCOLOR_REGCMT
OUTTAG_VARIABLE = ida_lines.SCOLOR_LOCNAME
OUTTAG_FUNCTION = ida_lines.SCOLOR_CNAME
OUTTAG_IMPORT = ida_lines.SCOLOR_IMPNAME
OUTTAG_GLOBAL = ida_lines.SCOLOR_DNAME
OUTTAG_MACRO = ida_lines.SCOLOR_MACRO
OUTTAG_TYPE = ida_lines.SCOLOR_HIDNAME
OUTTAG_OPERATOR = ida_lines.SCOLOR_ASMDIR
OUTTAG_DELIMITER = ida_lines.SCOLOR_SYMBOL
OUTTAG_LABEL = ida_lines.SCOLOR_ALTOP
OUTTAG_BUILTIN = ida_lines.SCOLOR_REG  # `this`

KEYWORDS = {
    "if",
    "else",
    "while",
    "for",
    "do",
    "switch",
    "case",
    "default",
    "break",
    "continue",
    "return",
    "goto",
    "sizeof",
    "__asm",
    "try",
    "catch",
    "throw",
}
CONSTANTS = {"nullptr", "true", "false", "NULL"}
TYPE_KEYWORDS = {
    "const",
    "volatile",
    "struct",
    "union",
    "enum",
    "class",
    "static",
    "__cdecl",
    "__stdcall",
    "__fastcall",
    "__thiscall",
    "__usercall",
    "__userpurge",
    "__pascal",
    "__vectorcall",
    "__golang",
    "__swiftcall",
    "__spoils",
    "__noreturn",
    "__hidden",
    "__return_ptr",
    "__struct_ptr",
    "__shifted",
    "__unaligned",
    "__ptr32",
    "__ptr64",
    "__restrict",
    "__far",
    "__near",
    "__high",
    "operator",
}
OPERATORS = {
    "=",
    "==",
    "!=",
    "<",
    ">",
    "<=",
    ">=",
    "+",
    "-",
    "*",
    "/",
    "%",
    "&",
    "|",
    "^",
    "~",
    "!",
    "&&",
    "||",
    "<<",
    ">>",
    "+=",
    "-=",
    "*=",
    "/=",
    "%=",
    "&=",
    "|=",
    "^=",
    "<<=",
    ">>=",
    "++",
    "--",
    "->",
    "?",
}

NUMBER_RE = re.compile(
    r"-?(?:0x[0-9A-Fa-f]+|\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)(?:u|U|l|L|i64|ui64|LL|uLL|ULL|f|F)*$"
)
IDENT_RE = re.compile(r"[A-Za-z_$~][\w$~]*$")
MACRO_RE = re.compile(r"_*[A-Z][A-Z0-9_]*$")
# a (possibly qualified) word, whitespace, or a single other character
TYPE_TOKEN_RE = re.compile(r"~?[\w$]+(?:::~?[\w$]+)*|\s+|[^\w\s$~]|~")

# Kinds of _tokenize tokens. Plain ints: faster to compare than Enum members.
TOK_ON: Final = 0  # SCOLOR_ON + tag; value is the tag
TOK_OFF: Final = 1  # SCOLOR_OFF + tag; value is the tag
TOK_RAW: Final = 2  # escape/address/inverse sequence, copied as is
TOK_TEXT: Final = 3  # printed text


class Retagger:
    """Owns the Hex-Rays hooks. The decompiler is only available once a
    database is open, so start() is retried on every database open."""

    class Hook(ida_hexrays.Hexrays_Hooks):
        @override
        def func_printed(self, cfunc: cfunc_t):
            try:
                with PERF.measure("pseudocode: retag"):
                    retag_cfunc(cfunc)
            except Exception:
                traceback.print_exc()
            return 0

    def __init__(self):
        self.hooks: Retagger.Hook | None = None

    def start(self):
        if ENABLED and self.hooks is None and ida_hexrays.init_hexrays_plugin():
            self.hooks = Retagger.Hook()
            self.hooks.hook()

    def stop(self):
        if self.hooks is not None:
            self.hooks.unhook()
            self.hooks = None


def retag_cfunc(cfunc: cfunc_t):
    lvars: set[str] = {lv.name for lv in cfunc.get_lvars()}  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    for sl in cfunc.get_pseudocode():  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        sl.line = retag_line(sl.line, lvars)  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]


def retag_line(line: str, lvars: set[str]):
    toks = _tokenize(line)

    # For each text token, the next non-blank text (to spot `name(`).
    next_text = [""] * len(toks)
    following = ""
    for i in range(len(toks) - 1, -1, -1):
        next_text[i] = following
        kind, val = toks[i]
        if kind == TOK_TEXT and val.strip():
            following = val.lstrip()

    out: list[str] = []
    stack: list[str] = []
    in_comment = False  # `//` runs to the end of the line
    for i, (kind, val) in enumerate(toks):
        if kind == TOK_ON:
            stack.append(val)
            out.append(SCOLOR_ON + val)  # pyright: ignore[reportUnknownArgumentType]
        elif kind == TOK_OFF:
            if stack:
                stack.pop()
            out.append(SCOLOR_OFF + val)  # pyright: ignore[reportUnknownArgumentType]
        elif kind == TOK_RAW:
            out.append(val)
        else:
            tag = stack[-1] if stack else None
            if not in_comment and _is_comment(val):
                in_comment = True
            pieces: list[tuple[str | None, str]]
            if in_comment:
                pieces = [(OUTTAG_COMMENT, val)]
            else:
                pieces = _classify(tag, val, next_text[i], lvars)
            for new_tag, piece in pieces:
                if new_tag is None or new_tag == tag:
                    out.append(piece)
                else:
                    out.append(SCOLOR_ON + new_tag + piece + SCOLOR_OFF + new_tag)  # pyright: ignore[reportUnknownArgumentType]
    return "".join(out)


def _tokenize(line: str) -> list[tuple[int, str]]:
    """Split a tagged line into (TOK_*, value) tokens."""
    toks: list[tuple[int, str]] = []
    text: list[str] = []
    i, n = 0, len(line)

    def flush():
        if text:
            toks.append((TOK_TEXT, "".join(text)))
            text.clear()

    while i < n:
        c = line[i]
        if c == SCOLOR_ON and i + 1 < n:
            flush()
            if line[i + 1] == SCOLOR_ADDR:
                toks.append((TOK_RAW, line[i : i + 2 + COLOR_ADDR_SIZE]))
                i += 2 + COLOR_ADDR_SIZE
            else:
                toks.append((TOK_ON, line[i + 1]))
                i += 2
        elif c == SCOLOR_OFF and i + 1 < n:
            flush()
            toks.append((TOK_OFF, line[i + 1]))
            i += 2
        elif c == SCOLOR_ESC and i + 1 < n:
            flush()
            toks.append((TOK_RAW, line[i : i + 2]))
            i += 2
        elif c == SCOLOR_INV:
            flush()
            toks.append((TOK_RAW, c))
            i += 1
        else:
            text.append(c)
            i += 1
    flush()
    return toks


def _classify(tag, text, next_text, lvars) -> list[tuple[str | None, str]]:
    """Return [(new_tag or None, text), ...] for one text run under `tag`."""
    word = text.strip()
    if not word:
        return [(None, text)]
    if tag == INTAG_COMMENT or _is_comment(text):
        return [(OUTTAG_COMMENT, text)]

    if tag == INTAG_KEYWORD:
        if NUMBER_RE.match(word) or word in CONSTANTS:
            return [(OUTTAG_NUMBER, text)]
        if word.startswith("'"):
            return [(OUTTAG_CHAR, text)]
        if word in KEYWORDS:
            return [(OUTTAG_KEYWORD, text)]
        return [(OUTTAG_LABEL, text)]

    if tag == INTAG_SYMBOL:
        if IDENT_RE.match(word):
            return [(OUTTAG_VARIABLE, text)]  # member name
        if word in OPERATORS:
            return [(OUTTAG_OPERATOR, text)]
        return [(OUTTAG_DELIMITER, text)]

    if tag in (INTAG_VAR, INTAG_VAR2):
        return [(OUTTAG_BUILTIN if word == "this" else OUTTAG_VARIABLE, text)]

    if tag == INTAG_STRING:
        return [(OUTTAG_CHAR if word.startswith("'") else OUTTAG_STRING, text)]

    if tag in INTAG_NAMES:
        return [(_classify_name(tag, word, next_text.startswith("(")), text)]

    if tag in (INTAG_TYPE, INTAG_DECL):
        return _split_type(text, next_text, lvars)

    return [(None, text)]


def _classify_name(tag, name, is_call):
    ea = ida_name.get_name_ea(ida_idaapi.BADADDR, name)
    if ea != ida_idaapi.BADADDR:
        if _is_function(ea):
            return OUTTAG_IMPORT if tag == ida_lines.SCOLOR_IMPNAME else OUTTAG_FUNCTION
        return OUTTAG_GLOBAL
    # Demangled or helper names do not resolve; guess from the shape.
    if MACRO_RE.match(name):
        return OUTTAG_MACRO
    if not is_call:
        return OUTTAG_GLOBAL
    return OUTTAG_IMPORT if tag == ida_lines.SCOLOR_IMPNAME else OUTTAG_FUNCTION


def _split_type(text, next_text, lvars):
    """Split a type/declaration span into type, keyword and variable pieces."""
    pieces = []
    tokens = TYPE_TOKEN_RE.findall(text)
    for i, tok in enumerate(tokens):
        if tok.isspace():
            pieces.append((None, tok))
        elif tok[0].isalnum() or tok[0] in "_$~":
            following = tokens[i + 1] if i + 1 < len(tokens) else next_text
            if tok == "this":
                pieces.append((OUTTAG_BUILTIN, tok))
            elif tok in lvars:
                pieces.append((OUTTAG_VARIABLE, tok))
            elif tok in TYPE_KEYWORDS:
                pieces.append((OUTTAG_KEYWORD, tok))
            elif following.startswith("("):
                # `name(` in a function header
                pieces.append((OUTTAG_FUNCTION, tok))
            else:
                pieces.append((OUTTAG_TYPE, tok))
        elif tok in ("*", "&"):
            pieces.append((OUTTAG_OPERATOR, tok))  # pointer / reference marks
        else:
            pieces.append((OUTTAG_DELIMITER, tok))
    return pieces


def _is_comment(text: str) -> bool:
    return text.lstrip().startswith(("//", "/*"))


def _is_function(ea):
    if ida_funcs.get_func(ea) is not None:
        return True
    if ida_bytes.is_code(ida_bytes.get_flags(ea)):
        return True
    tif = ida_typeinf.tinfo_t()
    return ida_nalt.get_tinfo(tif, ea) and (tif.is_func() or tif.is_funcptr())
