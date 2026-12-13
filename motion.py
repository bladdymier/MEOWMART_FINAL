"""All animations live here. Set ENABLED = False to turn every animation off."""
import re

from PyQt6.QtCore import QEasingCurve, QParallelAnimationGroup, QPoint, QPropertyAnimation, QVariantAnimation
from PyQt6.QtWidgets import QGraphicsDropShadowEffect, QGraphicsOpacityEffect

ENABLED = True
FAST = 160      # milliseconds, small things
NORMAL = 240    # milliseconds, pages and dialogs
SLOW = 450      # milliseconds, big entrances


def fade_in(widget, ms=NORMAL):
    """Fade a widget from invisible to normal. Do not use on a widget that already has a graphics effect."""
    if not ENABLED:
        return
    old = getattr(widget, "_fade", None)
    if old:
        old.stop()
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.finished.connect(lambda: widget.setGraphicsEffect(None))  # effects slow drawing, so remove it
    widget._fade = anim
    anim.start()


def fade_window(window, ms=NORMAL):
    """Call before window.show(). The whole window fades in."""
    if not ENABLED:
        return
    window.setWindowOpacity(0.0)
    anim = QPropertyAnimation(window, b"windowOpacity", window)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    window._win_fade = anim
    anim.start()


def shake(widget, distance=10, ms=360):
    """Wiggle a widget left and right. Used for a wrong password."""
    if not ENABLED:
        return
    old = getattr(widget, "_shake", None)
    if old:
        old.stop()
        widget.move(old.keyValueAt(0))
    base = widget.pos()
    anim = QPropertyAnimation(widget, b"pos", widget)
    anim.setDuration(ms)
    for t, dx in ((0, 0), (0.2, -distance), (0.4, distance), (0.6, -distance * 0.6), (0.8, distance * 0.6), (1, 0)):
        anim.setKeyValueAt(t, QPoint(base.x() + int(dx), base.y()))
    widget._shake = anim
    anim.start()


def count_up(label, text, ms=650):
    """Set label text. A number such as 1,440 or ₱1,440 counts up from its last value."""
    m = re.match(r"^(\D*)([\d,]+)$", text.strip())
    if not ENABLED or not m:
        label.setText(text)
        return
    prefix, end = m.group(1), int(m.group(2).replace(",", ""))
    start = getattr(label, "_shown", 0)
    label._shown = end
    old = getattr(label, "_count", None)
    if old:
        old.stop()
    if start == end:
        label.setText(text)
        return
    anim = QVariantAnimation(label)
    anim.setStartValue(start)
    anim.setEndValue(end)
    anim.setDuration(ms)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.valueChanged.connect(lambda v: label.setText("%s{:,}".format(int(v)) % prefix))
    anim.finished.connect(lambda: label.setText(text))
    label._count = anim
    anim.start()


class HoverLift:
    """Adds a soft shadow to a widget that grows while the mouse is over it."""

    def __init__(self, widget, blur=30, rise=8):
        self.effect = QGraphicsDropShadowEffect(widget)
        self.effect.setBlurRadius(0)
        self.effect.setOffset(0, 0)
        self.effect.setColor(widget.palette().shadow().color())
        widget.setGraphicsEffect(self.effect)
        self.group = QParallelAnimationGroup(widget)
        self.blur = QPropertyAnimation(self.effect, b"blurRadius", widget)
        self.lift = QPropertyAnimation(self.effect, b"yOffset", widget)
        for anim in (self.blur, self.lift):
            anim.setDuration(FAST + 40)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self.group.addAnimation(anim)
        self.blur_on, self.rise_on = blur, rise

    def _go(self, blur, rise):
        if not ENABLED:
            return
        self.group.stop()
        self.blur.setStartValue(self.effect.blurRadius())
        self.blur.setEndValue(blur)
        self.lift.setStartValue(self.effect.yOffset())
        self.lift.setEndValue(rise)
        self.group.start()

    def enter(self):
        self._go(self.blur_on, self.rise_on)

    def leave(self):
        self._go(0, 0)
