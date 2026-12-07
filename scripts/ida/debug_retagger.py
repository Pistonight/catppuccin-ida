"""
Debug probe for the pseudocode retagger, run inside IDA (File > Script
file... / Alt+F7) with a pseudocode window open.

For the function in the current (or first open) pseudocode window, writes per
line, with colour tags shown as {TAG:text}:

- orig:   the line as Hex-Rays prints it (tags before any retagging)
- raw:    orig as a Python repr, every byte as is (\\x01 = SCOLOR_ON, \\x02 =
          SCOLOR_OFF, the next byte the tag)
- retag:  orig run through retag_line() from this repo's
          src/catppuccin_ida/hexrays.py (not the installed copy, so edits
          show without reinstalling)
- shown:  the line in the pseudocode window now (what the installed plugin
          produced)
"""

import importlib.util
import string
import sys
import traceback
from pathlib import Path

import ida_funcs
import ida_hexrays
import ida_kernwin
import ida_lines

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
HEXRAYS_SOURCE = SRC / "catppuccin_ida" / "hexrays.py"
OUT = ROOT / ".cache" / "retagger_debug.txt"
SCOLOR_SEMSPAN: str = getattr(ida_lines, "SCOLOR_SEMSPAN", "\x36")  # IDA 9.5

# tag char -> name(s), e.g. "\x20" -> "REG"
TAG_NAMES: dict[str, str] = {}
for _name in dir(ida_lines):
    _value = getattr(ida_lines, _name)
    if (
        _name.startswith("SCOLOR_")
        and isinstance(_value, str)
        and len(_value) == 1
        and _name not in ("SCOLOR_ON", "SCOLOR_OFF", "SCOLOR_ESC", "SCOLOR_INV")
    ):
        _short = _name[len("SCOLOR_") :]
        TAG_NAMES[_value] = (
            TAG_NAMES[_value] + "/" + _short if _value in TAG_NAMES else _short
        )


def show_tags(line: str) -> str:
    """The line with tags made readable: {TAG:text}, @addr for address tags."""
    out: list[str] = []
    i, n = 0, len(line)
    while i < n:
        c = line[i]
        if c == ida_lines.SCOLOR_ON and i + 1 < n:
            tag = line[i + 1]
            if tag == ida_lines.SCOLOR_ADDR:
                out.append(
                    "@"
                    + line[i + 2 : i + 2 + ida_lines.COLOR_ADDR_SIZE].lstrip("0")
                    + " "
                )
                i += 2 + ida_lines.COLOR_ADDR_SIZE
            elif tag == SCOLOR_SEMSPAN and i + 2 < n:
                # semantic span: one kind byte follows the tag (1 name, 2 type)
                out.append(f"{{SEMSPAN{ord(line[i + 2])}:")
                i += 3
            else:
                out.append("{" + TAG_NAMES.get(tag, f"?{ord(tag):02x}") + ":")
                i += 2
        elif c == ida_lines.SCOLOR_OFF and i + 1 < n:
            out.append("}")
            i += 2
        elif c == ida_lines.SCOLOR_ESC and i + 1 < n:
            out.append(line[i + 1])
            i += 2
        elif c == ida_lines.SCOLOR_INV:
            out.append("<INV>")
            i += 1
        elif c in string.printable:
            out.append(c)
            i += 1
        else:
            out.append(f"\\x{ord(c):02x}")
            i += 1
    return "".join(out)


def load_repo_retagger():
    """This repo's hexrays.py, loaded under its own name next to the installed one."""
    if str(SRC) not in sys.path:
        sys.path.append(str(SRC))  # for catppuccin_common, if the plugin is not loaded
    spec = importlib.util.spec_from_file_location(
        "debug_retagger_catppuccin_ida_hexrays", HEXRAYS_SOURCE
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def find_vdui():
    vu = ida_hexrays.get_widget_vdui(ida_kernwin.get_current_widget())
    if vu is not None:
        return vu
    for letter in string.ascii_uppercase:
        widget = ida_kernwin.find_widget("Pseudocode-" + letter)
        if widget is not None:
            vu = ida_hexrays.get_widget_vdui(widget)
            if vu is not None:
                return vu
    return None


def original_lines(cfunc) -> list[str]:
    """Hex-Rays' own output: print_func with a plain printer skips func_printed."""
    printer = ida_hexrays.qstring_printer_t(cfunc, True)
    cfunc.print_func(printer)
    return printer.get_s().rstrip("\n").split("\n")


def main():
    if not ida_hexrays.init_hexrays_plugin():
        print("debug_retagger: no decompiler")
        return
    vu = find_vdui()
    if vu is None or vu.cfunc is None:
        print("debug_retagger: open a pseudocode window first")
        return
    cfunc = vu.cfunc
    name = ida_funcs.get_func_name(cfunc.entry_ea)

    retagger = load_repo_retagger()
    lvars = {lv.name for lv in cfunc.get_lvars()}
    orig = original_lines(cfunc)
    shown = [sl.line for sl in cfunc.get_pseudocode()]

    out: list[str] = [
        f"function {name} at {cfunc.entry_ea:#x}",
        f"lvars: {', '.join(sorted(lvars))}",
        f"tags: {', '.join(f'{v}={ord(k):02x}' for k, v in sorted(TAG_NAMES.items()))}",
        "",
    ]
    if len(orig) != len(shown):
        out += [f"note: {len(orig)} original lines, {len(shown)} shown", ""]
    for i in range(max(len(orig), len(shown))):
        text = ida_lines.tag_remove(shown[i] if i < len(shown) else orig[i])
        out.append(f"{i + 1:4d}  text:  {text}")
        if i < len(orig):
            out.append("      orig:  " + show_tags(orig[i]))
            out.append("      raw:   " + repr(orig[i]))
            try:
                out.append(
                    "      retag: " + show_tags(retagger.retag_line(orig[i], lvars))
                )
            except Exception:
                out.append(
                    "      retag: FAILED " + traceback.format_exc().replace("\n", " | ")
                )
        if i < len(shown):
            out.append("      shown: " + show_tags(shown[i]))
        out.append("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"debug_retagger: {name} ({len(shown)} lines) -> {OUT}")


try:
    main()
except Exception:
    traceback.print_exc()
