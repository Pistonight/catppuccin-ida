import os
from typing import Any, override

import ida_kernwin


# these modules refer to the bundled module
def PLUGIN_ENTRY():
    if os.environ.get("CATPPUCCIN_DISABLE") == "1" or not ida_kernwin.is_idaq():
        import ida_idaapi

        class CatppuccinStub(ida_idaapi.plugin_t):
            """Stub when running in non-GUI mode"""

            flags: int = ida_idaapi.PLUGIN_HIDE
            comment: str = "Catppuccin (non-GUI stub)"
            help: str = ""
            wanted_name: str = "Catppuccin"
            wanted_hotkey: str = ""

            def init(self):
                return ida_idaapi.PLUGIN_SKIP

            @override
            def run(self, arg: Any):  # pyright: ignore[reportAny]
                pass

            @override
            def term(self):
                pass

        return CatppuccinStub()
    from catppuccin_ida_gui import Catppuccin

    return Catppuccin()
