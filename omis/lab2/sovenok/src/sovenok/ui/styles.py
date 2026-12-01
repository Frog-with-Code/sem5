from __future__ import annotations

import os
import struct
import tempfile
from typing import Sequence
import zlib

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QLayout

try:
    from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

    HAS_MULTIMEDIA = True
except ImportError:
    HAS_MULTIMEDIA = False


def _write_png_rgba(
    path: str, width: int, height: int, pixels: Sequence[tuple[int, int, int, int]]
) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack("!I", len(data))
            + tag
            + data
            + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            r, g, b, a = pixels[y * width + x]
            raw.extend((r, g, b, a))

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw)))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as handle:
        handle.write(png_bytes)


def _ensure_arrow_icons() -> tuple[str, str]:
    icon_dir = os.path.join(tempfile.gettempdir(), "sovenok_ui_icons")
    os.makedirs(icon_dir, exist_ok=True)
    up_path = os.path.join(icon_dir, "arrow_up.png")
    down_path = os.path.join(icon_dir, "arrow_down.png")

    width, height = 10, 10
    fg: tuple[int, int, int, int] = (51, 65, 85, 255)
    bg: tuple[int, int, int, int] = (0, 0, 0, 0)

    down_pixels: list[tuple[int, int, int, int]] = [bg] * (width * height)
    up_pixels: list[tuple[int, int, int, int]] = [bg] * (width * height)

    spans = [(3, 1, 8), (4, 2, 7), (5, 3, 6), (6, 4, 5)]
    for row, start_col, end_col in spans:
        mirror_row = height - 1 - row
        for col in range(start_col, end_col + 1):
            down_pixels[row * width + col] = fg
            up_pixels[mirror_row * width + col] = fg

    _write_png_rgba(up_path, width, height, up_pixels)
    _write_png_rgba(down_path, width, height, down_pixels)
    return up_path.replace("\\", "/"), down_path.replace("\\", "/")


_ARROW_UP_ICON, _ARROW_DOWN_ICON = _ensure_arrow_icons()


KID_STYLE = """
QWidget#KidRoot { background-color: #fff7e6; }
QLabel { color: #1f2937; font-family: 'Segoe UI', 'DejaVu Sans', 'Noto Color Emoji', sans-serif; }
QPushButton {
    background-color: #ffffff;
    color: #374151;
    border: 2px solid #cbd5e1;
    border-radius: 10px;
    padding: 8px 16px;
    font-weight: 700;
    font-size: 14px;
}
QPushButton:hover { background-color: #f8fafc; }
QPushButton[kind="primary"] { background-color: #3b82f6; color: #ffffff; border: none; }
QPushButton[kind="primary"]:hover { background-color: #2563eb; }
QPushButton[kind="success"] { background-color: #22c55e; color: #ffffff; border: none; }
QPushButton[kind="success"]:hover { background-color: #16a34a; }
QPushButton[kind="warning"] { background-color: #f59e0b; color: #ffffff; border: none; }
QPushButton[kind="warning"]:hover { background-color: #d97706; }
QPushButton[kind="card"] {
    background-color: #ffffff;
    color: #1f2937;
    border: 2px solid #f0e2c4;
    border-radius: 18px;
    padding: 12px;
}
QPushButton[kind="card"]:hover { border-color: #f59e0b; background-color: #fffdf7; }
QPushButton[kind="answer"] {
    background-color: #ffffff;
    color: #1f2937;
    border: 3px solid #f0e2c4;
    border-radius: 18px;
    font-size: 28px;
    font-weight: 800;
    min-width: 150px;
    min-height: 100px;
}
QPushButton[kind="answer"]:hover { border-color: #3b82f6; }
QPushButton[kind="answer_bad"] {
    background-color: #fff1f1;
    color: #1f2937;
    border: 4px solid #ef4444;
    border-radius: 18px;
    font-size: 28px;
    font-weight: 800;
    min-width: 150px;
    min-height: 100px;
}
QFrame[card="true"] {
    background-color: #ffffff;
    border: 2px solid #f0e2c4;
    border-radius: 18px;
}
QFrame[hint="true"] {
    background-color: #eff6ff;
    border: 2px solid #93c5fd;
    border-radius: 14px;
}
"""

ADULT_STYLE = (
    """
QWidget#AdultRoot, QDialog { background-color: #f3f5f9; color: #1f2937; }
QLabel {
    color: #1f2937;
    font-family: 'Segoe UI', 'DejaVu Sans', 'Noto Color Emoji', sans-serif;
}
QFrame#Header { background-color: #ffffff; border-bottom: 1px solid #e5e7eb; }
QFrame[card="true"] {
    background-color: #ffffff;
    border: 1px solid #dbe1ea;
    border-radius: 10px;
}
QLineEdit, QComboBox, QDateEdit, QSpinBox, QListWidget, QTreeWidget, QTableWidget {
    background-color: #ffffff;
    color: #1f2937;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 14px;
}
QComboBox, QDateEdit, QSpinBox {
    padding-right: 26px;
}
QComboBox::drop-down, QDateEdit::drop-down {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 24px;
    border: none;
    border-left: 1px solid #e2e8f0;
    border-top-right-radius: 7px;
    border-bottom-right-radius: 7px;
    background-color: #f8fafc;
}
QSpinBox::up-button {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 22px;
    border: none;
    border-left: 1px solid #e2e8f0;
    border-bottom: 1px solid #e2e8f0;
    border-top-right-radius: 7px;
    background-color: #f8fafc;
}
QSpinBox::down-button {
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 22px;
    border: none;
    border-left: 1px solid #e2e8f0;
    border-bottom-right-radius: 7px;
    background-color: #f8fafc;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QComboBox::drop-down:hover, QDateEdit::drop-down:hover {
    background-color: #e2e8f0;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {
    border: 2px solid #3b82f6;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #1f2937;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
}
QHeaderView::section {
    background-color: #f8fafc;
    color: #374151;
    padding: 6px;
    border: none;
    border-bottom: 1px solid #e5e7eb;
    font-weight: 600;
}
QCheckBox {
    color: #1f2937;
    font-size: 15px;
    spacing: 10px;
    padding: 4px 0px;
}
QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border-radius: 5px;
    border: 2px solid #64748b;
    background-color: #ffffff;
}
QCheckBox::indicator:hover { border-color: #2563eb; }
QCheckBox::indicator:checked {
    background-color: #2563eb;
    border: 3px solid #93c5fd;
}
QRadioButton {
    color: #1f2937;
    spacing: 6px;
}
QRadioButton::indicator {
    width: 18px;
    height: 18px;
    border-radius: 11px;
    border: 2px solid #64748b;
    background-color: #ffffff;
}
QRadioButton::indicator:hover { border-color: #2563eb; }
QRadioButton::indicator:checked {
    background-color: #2563eb;
    border: 4px solid #bfdbfe;
}
QPushButton {
    background-color: #ffffff;
    color: #374151;
    border: 2px solid #cbd5e1;
    border-radius: 10px;
    padding: 8px 16px;
    font-weight: 700;
    font-size: 14px;
}
QPushButton:hover { background-color: #f1f5f9; }
QPushButton[kind="primary"] { background-color: #3b82f6; color: #ffffff; border: none; }
QPushButton[kind="primary"]:hover { background-color: #2563eb; }
QPushButton[kind="success"] { background-color: #22c55e; color: #ffffff; border: none; }
QPushButton[kind="success"]:hover { background-color: #16a34a; }
"""
    + f"""
QComboBox::down-arrow, QDateEdit::down-arrow {{
    image: url("{_ARROW_DOWN_ICON}");
    width: 10px;
    height: 10px;
}}
QSpinBox::up-arrow {{
    image: url("{_ARROW_UP_ICON}");
    width: 10px;
    height: 10px;
}}
QSpinBox::down-arrow {{
    image: url("{_ARROW_DOWN_ICON}");
    width: 10px;
    height: 10px;
}}
"""
)


class AudioPlayer:
    """Воспроизведение аудиофайлов заданий через QtMultimedia."""

    def __init__(self) -> None:
        self._player = None
        self._audio_output = None
        if HAS_MULTIMEDIA:
            self._audio_output = QAudioOutput()
            self._audio_output.setVolume(1.0)
            self._player = QMediaPlayer()
            self._player.setAudioOutput(self._audio_output)

    def play_file(self, file_path: str) -> bool:
        if not HAS_MULTIMEDIA or self._player is None:
            return False
        self._player.stop()
        if not file_path or not os.path.isfile(file_path):
            return False
        url = QUrl.fromLocalFile(os.path.abspath(file_path))
        if self._player.source() != url:
            self._player.setSource(url)
        self._player.setPosition(0)
        self._player.play()
        return True

    def stop(self) -> None:
        if self._player is not None:
            self._player.stop()


def clear_layout(layout: QLayout) -> None:
    """Удаляет все виджеты и вложенные макеты."""
    while layout.count():
        item = layout.takeAt(0)
        if item:
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            elif item.layout() is not None:
                clear_layout(item.layout())  # type: ignore


def render_media_on_label(
    label: QLabel, file_path: str, max_width: int = 420, max_height: int = 150
) -> None:
    """Отображает файл изображения через QPixmap либо смайлик/текст."""
    if file_path and os.path.isfile(file_path):
        pixmap = QPixmap(file_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(
                max_width,
                max_height,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            label.setText("")
            label.setPixmap(scaled)
            return

    label.setPixmap(QPixmap())
    label.setText(file_path if file_path else "Изображение отсутствует")
