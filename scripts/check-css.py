"""
Check the CSS sources against the config file.

    uv run scripts/check-css.py

For the CSS files listed in src/styles.txt:
- every `${...}` reference is a role (ctp-r-*) defined in the config file,
  or an @def declared in the CSS itself; colours (ctp-c-*) and definitions
  (ctp-d-*) are only for the roles to use
- every role is used exactly once, and every role is used
- no comment contains a dollar-brace sequence (IDA expands those even there)
"""

import re

# pyright: reportImplicitRelativeImport=false
from common.config import colors, definitions, load_config, roles
from common.errors import ScriptError, run
from common.paths import CONFIG_FILE, STYLES_LIST, rel
from tools.css_bundler import css_file_list

REF_RE = re.compile(r"\$\{([^}]*)\}")
DEF_RE = re.compile(r"^\s*@def\s+(\S+)", re.MULTILINE)
COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
ROLE_PREFIX = "ctp-r-"


def main():
    config = load_config()
    color_values = colors(config)
    role_names = {
        ROLE_PREFIX + name
        for name, _ in roles(config, color_values, definitions(config, color_values))
    }

    sources = {}
    for path in css_file_list(STYLES_LIST):
        sources[path] = path.read_text(encoding="utf-8")
    local_defs = {name for text in sources.values() for name in DEF_RE.findall(text)}

    errors = []
    uses = {}  # role -> ["src/file:line", ...]
    for path, text in sources.items():
        for m in COMMENT_RE.finditer(text):
            if "${" in m.group(0):
                line = text.count("\n", 0, m.start()) + 1
                errors.append(
                    f"{rel(path)}:{line}: comment contains a dollar-brace sequence"
                )
        code = COMMENT_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
        for lineno, line in enumerate(code.split("\n"), 1):
            for m in REF_RE.finditer(line):
                name, where = m.group(1), f"{rel(path)}:{lineno}"
                if name in role_names:
                    uses.setdefault(name, []).append(where)
                elif name in local_defs:
                    pass
                elif name.startswith(ROLE_PREFIX):
                    errors.append(
                        f"{where}: {name} is not a role in {rel(CONFIG_FILE)}"
                    )
                else:
                    errors.append(
                        f"{where}: {name} is not a role (CSS may only use {ROLE_PREFIX}* roles)"
                    )

    for name, places in sorted(uses.items()):
        if len(places) > 1:
            errors.append(
                f"{name} is used {len(places)} times ({', '.join(places)}); "
                "each role is for one place"
            )
    unused = sorted(role_names - set(uses))
    for name in unused:
        errors.append(f"{name} is defined in {rel(CONFIG_FILE)} but not used")

    for e in errors:
        print(e)
    if errors:
        raise ScriptError(f"{len(errors)} problem(s)")
    print(f"ok: {len(role_names)} roles, each used once")


if __name__ == "__main__":
    run(main)
