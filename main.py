#!/usr/bin/env python3
"""
Скрипт для подготовки фото и размещения на холсте.
TUI-интерфейс на Textual. Поддерживает одиночный файл или директорию.
"""

import os
import threading
from pathlib import Path

from PIL import Image, ImageDraw

from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    Log,
    Static,
)
from textual.binding import Binding
from textual.reactive import reactive


# ─────────────────────────────────────────────
#  Логика обработки фотографий
# ─────────────────────────────────────────────

SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}


def add_border(img: Image.Image, border_width: int = 1, color: str = "black") -> Image.Image:
    draw = ImageDraw.Draw(img)
    w, h = img.size
    for i in range(border_width):
        draw.rectangle([i, i, w - 1 - i, h - 1 - i], outline=color)
    return img


def process_photo(input_path: Path) -> Path:
    img = Image.open(input_path).convert("RGB")
    img = add_border(img, border_width=1, color="black")
    copy_path = input_path.with_name(input_path.stem + "_copy.jpg")
    img.save(copy_path, "JPEG", dpi=(300, 300), quality=95)
    return copy_path


def place_on_canvas(copy_path: Path, original_path: Path) -> Path:
    CANVAS_W, CANVAS_H = 1181, 1772
    DPI = 300

    canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), color="white")
    photo = Image.open(copy_path).convert("RGB")
    photo_w, photo_h = photo.size

    margin_x = (CANVAS_W - photo_w) // 2
    total_photos_h = photo_h * 2
    gap = (CANVAS_H - total_photos_h) // 3
    y1 = gap
    y2 = gap * 2 + photo_h

    canvas.paste(photo, (margin_x, y1))
    canvas.paste(photo, (margin_x, y2))

    output_path = original_path.with_name(original_path.stem + "_5x5USA.jpg")
    canvas.save(output_path, "JPEG", dpi=(DPI, DPI), quality=95)
    return output_path


def handle_single(path: Path, log_fn):
    try:
        log_fn(f"▶ Обработка: {path.name}")
        copy_path = process_photo(path)
        log_fn(f"  ✔ Копия с рамкой: {copy_path.name}")
        out = place_on_canvas(copy_path, path)
        log_fn(f"  ✔ Холст сохранён:  {out.name}")
        # Удаляем временный файл _copy.jpg
        copy_path.unlink()
        log_fn(f"  ✔ Временный файл удалён")
    except Exception as e:
        log_fn(f"  ✘ Ошибка: {e}")


def handle_directory(directory: Path, log_fn):
    photos = [
        f for f in sorted(directory.iterdir())
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXT
        and "_copy" not in f.stem
        and "_5x5USA" not in f.stem
    ]
    if not photos:
        log_fn("⚠ В директории не найдено поддерживаемых фото.")
        return
    log_fn(f"📁 Найдено фото: {len(photos)}")
    for i, photo in enumerate(photos, 1):
        log_fn(f"\n[{i}/{len(photos)}] {photo.name}")
        handle_single(photo, log_fn)
    log_fn("\n✅ Готово!")


# ─────────────────────────────────────────────
#  TUI-приложение
# ─────────────────────────────────────────────

CSS = """
Screen {
    background: #0d1117;
    color: #e6edf3;
}

Header {
    background: #161b22;
    color: #58a6ff;
    text-style: bold;
    height: 3;
}

Footer {
    background: #161b22;
    color: #8b949e;
}

#input-container {
    height: 4;
    background: #161b22;
    border-bottom: solid #30363d;
    layout: vertical;
    padding: 0;
}

#input-label {
    height: 1;
    color: #58a6ff;
    padding: 0 1;
    text-style: bold;
    content-align: left middle;
}

#path-input {
    height: 3;
    background: #0d1117;
    border: solid #30363d;
    padding: 0 1;
}

#path-input > Input {
    background: #0d1117;
    border: none;
}

#log-box {
    height: 1fr;
    background: #0d1117;
    color: #e6edf3;
    scrollbar-color: #30363d #0d1117;
    padding: 0 1;
}

#button-bar {
    height: 5;
    background: #161b22;
    border-top: solid #30363d;
    layout: horizontal;
    align: center middle;
    padding: 0 2;
}

Button {
    margin: 0 1;
    min-width: 20;
}

#btn-run {
    background: #238636;
    color: #ffffff;
    border: solid #2ea043;
}

#btn-run:hover {
    background: #2ea043;
}

#btn-run:disabled {
    background: #21262d;
    color: #484f58;
    border: solid #30363d;
}

#btn-clear {
    background: #21262d;
    color: #8b949e;
    border: solid #30363d;
}

#btn-clear:hover {
    background: #30363d;
    color: #e6edf3;
}
"""


class PhotoCanvasApp(App):
    """TUI для обработки фотографий и размещения на холсте 5x5."""

    CSS = CSS
    TITLE = "Photo Canvas 5×5 USA"
    BINDINGS = [
        Binding("ctrl+r", "run", "Запустить", show=True),
        Binding("ctrl+l", "clear_log", "Очистить лог", show=True),
        Binding("ctrl+q", "quit", "Выход", show=True),
    ]

    is_running: reactive[bool] = reactive(False)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical():
            with Vertical(id="input-container"):
                yield Static("📂 Путь к фото или директории:", id="input-label")
                yield Input(id="path-input", placeholder="Введите полный путь...")
            yield Log(id="log-box", auto_scroll=True)
            with Horizontal(id="button-bar"):
                yield Button("▶  Запустить", id="btn-run")
                yield Button("⌫  Очистить лог", id="btn-clear")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(Log).write_line(
            "Добро пожаловать в Photo Canvas 5×5 USA!\n"
            "Введите полный путь к фото или директории,\n"
            "затем нажмите ▶ Запустить (или Ctrl+R).\n"
        )

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if not self.is_running:
            self.action_run()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-run":
            self.action_run()
        elif event.button.id == "btn-clear":
            self.action_clear_log()

    def watch_is_running(self, running: bool) -> None:
        btn = self.query_one("#btn-run", Button)
        btn.disabled = running
        if running:
            btn.label = "⏳ Обработка..."
        else:
            btn.label = "▶  Запустить"

    def action_run(self) -> None:
        if self.is_running:
            return
        
        path_str = self.query_one("#path-input", Input).value.strip()
        if not path_str:
            self.notify("Укажите путь!", severity="warning")
            return
        
        # Удаляем кавычки со всех сторон
        path_str = path_str.strip('"\'')
        
        path = Path(path_str).expanduser()
        
        if not path.exists():
            self.notify(f"Путь не найден: {path}", severity="error")
            return
        
        if path.is_file() and path.suffix.lower() not in SUPPORTED_EXT:
            self.notify(f"Неподдерживаемый формат: {path.suffix}", severity="error")
            return
        
        self.is_running = True
        thread = threading.Thread(target=self._run_in_thread, args=(path,), daemon=True)
        thread.start()

    def _run_in_thread(self, path: Path) -> None:
        log = self.query_one(Log)

        def log_fn(msg: str):
            self.call_from_thread(log.write_line, msg)

        log_fn("─" * 50)
        if path.is_dir():
            log_fn(f"📁 Режим: директория\n   {path}\n")
            handle_directory(path, log_fn)
        else:
            log_fn(f"🖼 Режим: одиночное фото\n   {path}\n")
            handle_single(path, log_fn)
            log_fn("\n✅ Готово!")

        log_fn("─" * 50)
        self.call_from_thread(setattr, self, "is_running", False)

    def action_clear_log(self) -> None:
        self.query_one(Log).clear()

    def action_quit(self) -> None:
        self.exit()


if __name__ == "__main__":
    app = PhotoCanvasApp()
    app.run()