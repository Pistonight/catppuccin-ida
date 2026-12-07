from typing import Any, override

import ida_idaapi
import ida_kernwin

from catppuccin_common.perf import Perf
from catppuccin_ida.chrome import Chrome, theme_dir
from catppuccin_ida.copy_theme import CopyResult, copy_theme, installed_theme_dir
from catppuccin_ida.hexrays import Retagger

PERF = Perf(__name__).enable()


class _UiHooks(ida_kernwin.UI_Hooks):
    def __init__(self, retagger: Retagger):
        super().__init__()
        self.retagger: Retagger = retagger

    @override
    def database_inited(self, is_new_database: int, idc_script: str):
        self.retagger.start()

    @override
    def database_closed(self):
        self.retagger.stop()


class Catppuccin(ida_idaapi.plugin_t):
    # PLUGIN_FIX makes it load at startup, so title bars are styled before everything else.
    # The decompiler hooks attach once a database opens.
    flags: int = ida_idaapi.PLUGIN_FIX | ida_idaapi.PLUGIN_HIDE
    comment: str = "Catppuccin pseudocode colours and window chrome"
    help: str = ""
    wanted_name: str = "Catppuccin"
    wanted_hotkey: str = ""

    # Set by init() only when the theme is active; IDA calls term() even
    # after init() returned PLUGIN_SKIP.
    chrome: Chrome | None = None
    retagger: Retagger | None = None
    ui_hooks: _UiHooks | None = None

    def init(self):
        # Before the theme check: a theme copied now shows after a restart
        copied = copy_theme()
        directory = theme_dir()
        if copied == CopyResult.INSTALLED:
            print(
                f"catppuccin: installed the theme to {installed_theme_dir()}; select `catppuccin` in Options > Colors..., then restart IDA"
            )
        elif copied == CopyResult.UPDATED and directory is not None:
            print("catppuccin: the theme was updated; restart IDA to see the changes")
        if directory is None:
            return ida_idaapi.PLUGIN_SKIP
        with PERF.measure("init: chrome", report=True):
            self.chrome = Chrome(directory)
        with PERF.measure("init: pseudocode hooks", report=True):
            self.retagger = Retagger()
            self.retagger.start()
        with PERF.measure("init: ui hooks", report=True):
            self.ui_hooks = _UiHooks(self.retagger)
            self.ui_hooks.hook()
        return ida_idaapi.PLUGIN_KEEP

    @override
    def run(self, arg: Any):  # pyright: ignore[reportAny]
        pass

    @override
    def term(self):
        if self.ui_hooks is not None:
            self.ui_hooks.unhook()
        if self.retagger is not None:
            self.retagger.stop()
        if self.chrome is not None:
            self.chrome.stop()
        Perf.stop_all()
