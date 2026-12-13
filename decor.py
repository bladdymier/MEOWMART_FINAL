"""Login screen decoration: paw pattern background and a card with wiggling cat ears.

Edit the numbers in the CONFIG block to change the look.
"""
import math

from PyQt6.QtCore import QPointF, Qt, QVariantAnimation
from PyQt6.QtGui import QBrush, QColor, QPainter, QPixmap, QPolygonF, QRadialGradient
from PyQt6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QVBoxLayout, QWidget

from theme import PALETTE

# ---------- CONFIG ----------
PAW_ALPHA = 13          # paw opacity, 0 to 255 (13 is about 5 percent)
PAW_TILE = 140          # size in pixels of one repeating square
GLOW_ALPHA = 31         # teal glow in the top right corner, 0 to 255
EAR_HALF_WIDTH = 24     # ear triangle is 48 wide
EAR_HALF_HEIGHT = 17    # and 34 tall
EAR_INSET = 28          # distance from the card side to the ear
EAR_RISE = 26           # how far the ear sticks out above the card
EAR_REST = 14           # resting tilt in degrees
EAR_PEAK = 2            # tilt at the top of a wiggle
CYCLE_MS = 5000         # one full wiggle cycle
SHADOW_PAD = 40         # free space around the card so the shadow is not clipped


def make_paw_tile():
    """Draws one paw print on a transparent square. The window repeats it as a pattern."""
    tile = QPixmap(PAW_TILE, PAW_TILE)
    tile.fill(Qt.GlobalColor.transparent)
    p = QPainter(tile)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    color = QColor(PALETTE["acc"])
    color.setAlpha(PAW_ALPHA)
    p.setBrush(color)
    p.drawEllipse(QPointF(70, 84), 15, 12)                     # pad
    for x, y in ((50, 62), (62, 51), (78, 51), (90, 62)):      # four toes
        p.drawEllipse(QPointF(x, y), 6.5, 6.5)
    p.end()
    return tile


def paint_backdrop(widget, tile):
    """Call from a paintEvent. Fills the window with color, glow, and paw pattern."""
    p = QPainter(widget)
    p.fillRect(widget.rect(), QColor(PALETTE["bg"]))
    glow_color = QColor(PALETTE["acc"])
    glow_color.setAlpha(GLOW_ALPHA)
    glow = QRadialGradient(widget.width() * 0.85, -widget.height() * 0.1, 700)
    glow.setColorAt(0, glow_color)
    glow_color.setAlpha(0)
    glow.setColorAt(1, glow_color)
    p.fillRect(widget.rect(), glow)
    p.fillRect(widget.rect(), QBrush(tile))
    p.end()


def keyed_angle(t, rise_at, peak_at, rest, peak):
    """Ear tilt at time t (0 to 1): rest, rise to peak, then ease back to rest."""
    if rise_at <= t < peak_at:
        return rest + (peak - rest) * (t - rise_at) / (peak_at - rise_at)
    if t >= peak_at:
        return peak + (rest - peak) * (t - peak_at) / (1 - peak_at)
    return rest


class _Ears(QWidget):
    """Transparent layer on top of the card. Draws the two ears."""

    def __init__(self, card):
        super().__init__(card)
        self.card = card
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PALETTE["card"]))
        box = self.card.inner.geometry()
        t = self.card.phase
        ears = ((box.left() + EAR_INSET + EAR_HALF_WIDTH, -keyed_angle(t, 0.86, 0.92, EAR_REST, EAR_PEAK)),
                (box.right() - EAR_INSET - EAR_HALF_WIDTH, keyed_angle(t, 0.80, 0.86, EAR_REST, EAR_PEAK)))
        for cx, angle in ears:
            p.save()
            p.translate(cx, box.top() - EAR_RISE + EAR_HALF_HEIGHT)
            p.rotate(angle)
            p.drawPolygon(QPolygonF([QPointF(-EAR_HALF_WIDTH, EAR_HALF_HEIGHT),
                                     QPointF(EAR_HALF_WIDTH, EAR_HALF_HEIGHT),
                                     QPointF(0, -EAR_HALF_HEIGHT)]))
            p.restore()


class CatCard(QWidget):
    """Put your form widgets inside card.inner. The ears and shadow come for free."""

    def __init__(self, card_width=390):
        super().__init__()
        self.phase = 0.0
        self.setFixedWidth(card_width + 2 * SHADOW_PAD)
        self.inner = QFrame()
        self.inner.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(SHADOW_PAD, EAR_RISE + 10, SHADOW_PAD, SHADOW_PAD + 10)
        lay.addWidget(self.inner)
        shadow = QGraphicsDropShadowEffect(self.inner)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 16)
        shadow.setColor(QColor(0, 0, 0, 110))
        self.inner.setGraphicsEffect(shadow)
        self.ears = _Ears(self)
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setDuration(CYCLE_MS)
        self.anim.setLoopCount(-1)
        self.anim.valueChanged.connect(self.tick)
        self.anim.start()

    def tick(self, value):
        self.phase = float(value)
        self.ears.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.ears.setGeometry(self.rect())
        self.ears.raise_()
