"""
RowDelegate: draws the rows of IDA's lists (Functions, Local Types, ...) for
the theme. IconSwap puts it on every view that has a plain
QStyledItemDelegate. It draws like one, except:

- original IDA icons are swapped for the theme's (IconSwap)
- extern rows (Functions window): IDA gives them a background of the
  extern line prefix colour (ida-view.gutter.line-pfx.extern, which also
  colours `extern:` addresses in the disassembly) faded over the list
  background, or for the selected row, the same colour lightened towards
  white. They get the plain background instead (the view's own selection
  colour when selected), with the text in the extern colour.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QPalette
from PySide6.QtWidgets import QStyledItemDelegate

from catppuccin_common.color_gen import CHOOSER__EXTERN_ROW, CHOOSER__EXTERN_TEXT
from catppuccin_common.perf import Perf

PERF = Perf(__name__)

EXTERN_ROW = QColor(CHOOSER__EXTERN_ROW)
EXTERN_TEXT = QColor(CHOOSER__EXTERN_TEXT)
WHITE = QColor(255, 255, 255)  # IDA lightens the selected row's colour towards it
# Per channel, how far a background may be from the extern colour faded over
# the list background (rounding) and still count as an extern row
TINT_TOLERANCE = 3


def _is_tint(color, tint, base):
    """Whether `color` (with its alpha, drawn over `base`) is `tint` faded
    over `base` by some amount, however IDA blends it (an alpha, or
    pre-mixed)."""
    alpha = color.alphaF()
    bases = (base.red(), base.green(), base.blue())
    tints = (tint.red(), tint.green(), tint.blue())
    drawn = [
        b + alpha * (c - b)
        for c, b in zip((color.red(), color.green(), color.blue()), bases)
    ]
    # How far towards the tint, read off the channel where tint and base differ most
    channel = max(range(3), key=lambda i: abs(tints[i] - bases[i]))
    span = tints[channel] - bases[channel]
    if abs(span) < 16:
        return False  # tint too close to the background to tell
    amount = (drawn[channel] - bases[channel]) / span
    if not 0.05 <= amount <= 1.0:
        return False
    return all(
        abs(b + amount * (t - b) - d) <= TINT_TOLERANCE
        for t, b, d in zip(tints, bases, drawn)
    )


class RowDelegate(QStyledItemDelegate):
    """A plain item delegate, except for the theme's icons and extern rows."""

    def __init__(self, swap, parent):
        super().__init__(parent)
        self.swap = swap  # IconSwap
        self.extern_cache = {}  # (background rgba, base rgba) -> extern row?

    def initStyleOption(self, option, index):
        with PERF.measure("rows: row"):
            super().initStyleOption(option, index)
            # `icon` and `backgroundBrush` exist at runtime but are missing
            # from PySide's type stubs
            replacement = self.swap.icon(option.icon)
            if replacement is not None:
                option.icon = replacement
            brush = option.backgroundBrush
            if brush.style() != Qt.BrushStyle.NoBrush and self._is_extern(
                brush.color(), option.palette
            ):
                option.backgroundBrush = QBrush()
                option.palette.setColor(QPalette.ColorRole.Text, EXTERN_TEXT)
                option.palette.setColor(QPalette.ColorRole.HighlightedText, EXTERN_TEXT)

    def _is_extern(self, color, palette):
        base = palette.color(QPalette.ColorRole.Base)
        key = (color.rgba(), base.rgba())
        if key not in self.extern_cache:
            self.extern_cache[key] = extern = _is_tint(
                color, EXTERN_ROW, base
            ) or _is_tint(color, EXTERN_ROW, WHITE)
            PERF.note(
                f"rows: background {color.name(QColor.NameFormat.HexArgb)} over "
                f"{base.name()}: {'extern' if extern else 'kept'}"
            )
        return self.extern_cache[key]
