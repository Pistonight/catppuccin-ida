"""The colour config file (common.paths.CONFIG_FILE).

Generated CSS variables are ctp-<kind>-<name>:
  ctp-c-<name>  colours: `palette` entries and `tints`
  ctp-d-<name>  definitions: aliases of colours
  ctp-r-<name>  roles: nested; namespaces joined with `--`

Within the file, values refer to other entries without the ctp- prefix
(`c-green`, `d-keyword`). Tints and definitions refer to palette colours
(tints: palette only; definitions: any colour); roles refer to colours or
definitions, never to other roles.
"""

import json
import re

import yaml

from .errors import ScriptError
from .paths import CONFIG_FILE, ROOT, rel

# Config sections holding roles, one per build that uses them
CSS_ROLES = "roles"  # the CSS (ctp-r-* in the theme)
PYTHON_COLORS = (
    "python-colors"  # the plugin, via src/color_gen.py (scripts/build-css.py)
)
ICON_COLORS = "icon-colors"  # generated SVGs (scripts/build-icons.py)

NAME_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}")
DEFAULT_TINT_BASE = "c-base"


def load_version() -> str:
    return (ROOT / "VERSION").read_text().strip()


def load_plugin_name() -> str:
    """The plugin's name in ida-plugin.json: its folder under IDA's plugins/
    (hcli installs it there by this name)."""
    manifest = json.loads((ROOT / "ida-plugin.json").read_text(encoding="utf-8"))  # pyright: ignore[reportAny]
    return str(manifest["plugin"]["name"])  # pyright: ignore[reportAny]


def _fail(msg):
    raise ScriptError(f"{rel(CONFIG_FILE)}: {msg}")


def _check_name(name, where):
    if not isinstance(name, str) or not NAME_RE.fullmatch(name):
        _fail(
            f"{where}: invalid name {name!r} (lowercase words joined by single dashes)"
        )


def load_config():
    """The parsed config file."""
    if not CONFIG_FILE.is_file():
        raise ScriptError(f"missing {rel(CONFIG_FILE)}")
    with CONFIG_FILE.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        _fail("expected a mapping at the top level")
    for section in (
        "palette",
        "tints",
        "definitions",
        CSS_ROLES,
        PYTHON_COLORS,
        ICON_COLORS,
    ):
        if not isinstance(data.get(section), dict):
            _fail(f"missing section `{section}`")
    return data


def _rgb(hex_color):
    return tuple(int(hex_color[i : i + 2], 16) for i in (1, 3, 5))


def _format_alpha(alpha):
    text = f"{alpha:.2f}"
    return text if float(text) == alpha else repr(alpha)


def colors(config):
    """ctp-c-* values by name (without prefix), as CSS colour strings."""
    out = {}
    for name, value in config["palette"].items():
        _check_name(name, "palette")
        if not isinstance(value, str) or not HEX_RE.fullmatch(value):
            _fail(f"palette.{name}: expected a '#rrggbb' hex colour, got {value!r}")
        out[name] = value.lower()

    def palette_rgb(ref, where):
        if (
            not isinstance(ref, str)
            or not ref.startswith("c-")
            or ref[2:] not in config["palette"]
        ):
            _fail(f"{where}: {ref!r} is not a palette colour (c-<name>)")
        return _rgb(out[ref[2:]])

    for name, tint in config["tints"].items():
        _check_name(name, "tints")
        where = f"tints.{name}"
        if name in out:
            _fail(f"{where}: name already used by the palette")
        if not isinstance(tint, dict) or "color" not in tint:
            _fail(
                f"{where}: expected {{ color: c-<name>, amount: x }} or {{ color: ..., alpha: x }}"
            )
        color = palette_rgb(tint["color"], where + ".color")
        if ("amount" in tint) == ("alpha" in tint):
            _fail(
                f"{where}: give exactly one of `amount` (blend) or `alpha` (translucent)"
            )
        if "alpha" in tint:
            if "onto" in tint:
                _fail(f"{where}: `onto` only applies to `amount` tints")
            r, g, b = color
            out[name] = f"rgba({r}, {g}, {b}, {_format_alpha(tint['alpha'])})"
        else:
            base = palette_rgb(tint.get("onto", DEFAULT_TINT_BASE), where + ".onto")
            amount = tint["amount"]
            mixed = tuple(round(b + amount * (c - b)) for c, b in zip(color, base))
            r, g, b = mixed
            out[name] = f"#{r:02x}{g:02x}{b:02x}"
    return out


def _check_ref(ref, allowed, known, where):
    """`ref` must be <kind>-<name> with kind in `allowed` and name in known[kind]."""
    if isinstance(ref, str):
        kind, _, name = ref.partition("-")
        if kind in allowed and name in known[kind]:
            return
    _fail(
        f"{where}: {ref!r} must refer to {' or '.join(f'{k}-<name>' for k in allowed)}"
    )


def definitions(config, color_values):
    """ctp-d-* by name: the c- reference each one points at."""
    out = {}
    for name, ref in config["definitions"].items():
        _check_name(name, "definitions")
        _check_ref(ref, ("c",), {"c": color_values}, f"definitions.{name}")
        out[name] = ref
    return out


def roles(config, color_values, definition_values, section=CSS_ROLES):
    """The roles in one config section (CSS_ROLES, PYTHON_COLORS or
    ICON_COLORS), in file order: [(name, reference)], name joined with `--`
    and without the section."""
    known = {"c": color_values, "d": definition_values}
    out = []

    def walk(node, path):
        for key, value in node.items():
            _check_name(key, ".".join([section] + path))
            here = path + [key]
            if isinstance(value, dict):
                walk(value, here)
            else:
                _check_ref(value, ("c", "d"), known, ".".join([section] + here))
                out.append(("--".join(here), value))

    for key, value in config[section].items():
        if not isinstance(value, dict):
            _fail(f"{section}.{key}: expected a namespace")
        walk({key: value}, [])
    return out


def resolve(ref, color_values, definition_values):
    """The final colour value of a c- or d- reference."""
    if ref.startswith("d-"):
        ref = definition_values[ref[2:]]
    return color_values[ref[2:]]
