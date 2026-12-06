"""Qtile bar widget: CPU package temp, hover popup with the rest of the sensors."""

from __future__ import annotations

from pathlib import Path

from libqtile.log_utils import logger
from libqtile.popup import Popup
from libqtile.widget import base

HWMON = Path("/sys/class/hwmon")

# X570 AORUS ELITE WIFI — gigabyte_wmi has no sysfs labels.
GIGABYTE_LABELS = {
    1: "System",
    2: "PCH",
    3: "CPU (board)",
    4: "MOS",
    5: "SoC",
    6: "VRM",
}

# Skip ACPI thermal zones; on this board they sit at a fake 16.8 °C.
SKIP_CHIPS = {"acpitz", "ucsi_source_psy_0_00081"}


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text().strip()
    except OSError:
        return None


def _read_milli(path: Path) -> float | None:
    raw = _read_text(path)
    if raw is None:
        return None
    try:
        return int(raw) / 1000.0
    except ValueError:
        return None


def _read_int(path: Path) -> int | None:
    raw = _read_text(path)
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _chips() -> dict[str, list[Path]]:
    found: dict[str, list[Path]] = {}
    try:
        dirs = list(HWMON.iterdir())
    except OSError:
        return found
    for hw in dirs:
        name = _read_text(hw / "name")
        if not name or name in SKIP_CHIPS:
            continue
        found.setdefault(name, []).append(hw)
    return found


def _nvme_model(hw: Path) -> str:
    device = hw / "device"
    try:
        resolved = device.resolve()
    except OSError:
        return "NVMe"
    for part in resolved.parts:
        if part.startswith("nvme") and part[4:].isdigit():
            model = _read_text(Path("/sys/class/nvme") / part / "model")
            if model:
                bits = model.split()
                if bits[0] == "Samsung" and len(bits) >= 3:
                    return f"{bits[0]} {bits[2]}"
                return bits[0]
    return "NVMe"


def _fmt_c(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.0f}°C"


def collect() -> dict:
    """Snapshot used by the bar and the hover popup."""
    rows: list[tuple[str, str, str]] = []
    cpu: float | None = None
    chips = _chips()

    for hw in chips.get("k10temp", []):
        for temp in sorted(hw.glob("temp*_input")):
            idx = temp.name[4:].split("_", 1)[0]
            label = _read_text(hw / f"temp{idx}_label") or f"temp{idx}"
            value = _read_milli(temp)
            if label == "Tctl":
                cpu = value
                rows.append(("CPU", "Tctl", _fmt_c(value)))
            elif label == "Tccd1":
                rows.append(("CPU", "CCD1", _fmt_c(value)))
            elif label == "Tccd2":
                rows.append(("CPU", "CCD2", _fmt_c(value)))
            else:
                rows.append(("CPU", label, _fmt_c(value)))

    for hw in chips.get("amdgpu", []):
        mapping = {
            "edge": "Edge",
            "junction": "Hotspot",
            "mem": "Memory",
        }
        for temp in sorted(hw.glob("temp*_input")):
            idx = temp.name[4:].split("_", 1)[0]
            label = _read_text(hw / f"temp{idx}_label") or f"temp{idx}"
            rows.append(("GPU", mapping.get(label, label), _fmt_c(_read_milli(temp))))
        fan = _read_int(hw / "fan1_input")
        if fan:
            rows.append(("GPU", "Fan", f"{fan} RPM"))
        pwm = _read_int(hw / "pwm1")
        pwm_max = _read_int(hw / "pwm1_max") or 255
        if pwm is not None and pwm_max:
            rows.append(("GPU", "Fan PWM", f"{round(pwm / pwm_max * 100)}%"))
        raw_power = _read_int(hw / "power1_average")
        if raw_power:
            rows.append(("GPU", "Power", f"{raw_power / 1_000_000:.0f} W"))

    for hw in chips.get("nvme", []):
        model = _nvme_model(hw)
        for temp in sorted(hw.glob("temp*_input")):
            idx = temp.name[4:].split("_", 1)[0]
            label = _read_text(hw / f"temp{idx}_label") or "Composite"
            value = _read_milli(temp)
            if label in ("", "Composite", "Sensor 1"):
                if label == "Sensor 1":
                    continue
                rows.append(("NVMe", model, _fmt_c(value)))
            elif label == "Sensor 2":
                rows.append(("NVMe", f"{model} NAND", _fmt_c(value)))
            else:
                rows.append(("NVMe", f"{model} {label}", _fmt_c(value)))

    for hw in chips.get("gigabyte_wmi", []):
        for temp in sorted(hw.glob("temp*_input")):
            idx = int(temp.name[4:].split("_", 1)[0])
            label = GIGABYTE_LABELS.get(idx, f"temp{idx}")
            rows.append(("Board", label, _fmt_c(_read_milli(temp))))

    for name, hws in chips.items():
        if name.startswith("iwlwifi"):
            for hw in hws:
                value = _read_milli(hw / "temp1_input")
                rows.append(("Wi-Fi", "9260", _fmt_c(value)))

    return {"cpu": cpu, "rows": rows}


def format_popup(snap: dict) -> str:
    rows: list[tuple[str, str, str]] = snap.get("rows") or []
    if not rows:
        return "<b>Temperatures</b>\n  no sensors"
    lines = ["<b>Temperatures</b>"]
    last_section = None
    for section, label, value in rows:
        if section != last_section:
            lines.append(f"<b>{section}</b>")
            last_section = section
        lines.append(f"  {label:<16}{value:>8}")
    return "\n".join(lines)


def format_plain(snap: dict) -> str:
    rows: list[tuple[str, str, str]] = snap.get("rows") or []
    if not rows:
        return "no sensors"
    lines = []
    last_section = None
    for section, label, value in rows:
        if section != last_section:
            lines.append(f"{section}")
            last_section = section
        lines.append(f"  {label:<16}{value:>8}")
    return "\n".join(lines)


class HwmonTemps(base.BackgroundPoll):
    """CPU Tctl in the bar; hover for CPU / GPU / NVMe / board / Wi-Fi."""

    defaults = [
        ("update_interval", 5, "Seconds between hwmon reads."),
        ("threshold", 80, "CPU Tctl above this uses foreground_alert."),
        ("foreground_alert", "#ff5555", "Colour when CPU is over threshold."),
        (
            "format",
            "🌡  CPU: {temp:.0f}°C",
            "Bar text. ``{temp}`` is CPU Tctl in °C.",
        ),
        ("popup_font", "Ubuntu Mono", "Font inside the hover popup."),
        ("popup_fontsize", 13, "Font size inside the hover popup."),
        ("popup_padding", 10, "Inner padding of the hover popup."),
        ("popup_border_width", 2, "Popup border width."),
        ("hide_delay", 0.4, "Seconds after mouse leave before the popup hides."),
    ]

    def __init__(self, **config):
        base.BackgroundPoll.__init__(self, "🌡  CPU: --°C", **config)
        self.add_defaults(HwmonTemps.defaults)
        self._snap: dict = {"cpu": None, "rows": []}
        self._popup: Popup | None = None
        self._hide_timer = None
        self._foreground_normal = None

    def _configure(self, qtile, bar):
        base.BackgroundPoll._configure(self, qtile, bar)
        self._foreground_normal = self.foreground

    def poll(self):
        try:
            self._snap = collect()
        except Exception:
            logger.exception("hwmon temp poll failed")
            return "🌡  CPU: n/a"
        cpu = self._snap.get("cpu")
        if cpu is None:
            if self.layout:
                self.layout.colour = self._foreground_normal or self.foreground
            return "🌡  CPU: n/a"
        if self.layout:
            if cpu >= self.threshold:
                self.layout.colour = self.foreground_alert
            else:
                self.layout.colour = self._foreground_normal or self.foreground
        return self.format.format(temp=cpu)

    def _cancel_hide(self):
        timer = self._hide_timer
        self._hide_timer = None
        if timer is not None:
            try:
                timer.cancel()
            except Exception:
                pass

    def _popup_xy(self, width: int, height: int) -> tuple[int, int]:
        bar = self.bar
        win = getattr(bar, "window", None)
        bar_x = getattr(win, "x", None)
        bar_y = getattr(win, "y", None)
        if bar_x is None:
            bar_x = bar.screen.x
        if bar_y is None:
            bar_y = bar.screen.y
        x = int(bar_x) + int(self.offsetx)
        y = int(bar_y) + int(bar.height) + 4
        screen = bar.screen
        max_x = screen.x + screen.width - width - 8
        max_y = screen.y + screen.height - height - 8
        x = max(screen.x + 8, min(x, max_x))
        y = max(screen.y + 8, min(y, max_y))
        return x, y

    def _color(self, value) -> str:
        if isinstance(value, (list, tuple)):
            return value[0]
        return value

    def _ensure_popup(self) -> Popup | None:
        if self._popup is not None:
            return self._popup
        try:
            self._popup = Popup(
                self.qtile,
                x=0,
                y=0,
                width=280,
                height=220,
                font=self.popup_font,
                fontsize=self.popup_fontsize,
                foreground=self._color(self.foreground),
                background=self._color(self.background),
                border=self._color(self.foreground),
                border_width=self.popup_border_width,
                horizontal_padding=self.popup_padding,
                vertical_padding=self.popup_padding,
                wrap=False,
                opacity=0.96,
            )
            self._popup.win.process_pointer_enter = lambda *_: self._cancel_hide()
            self._popup.win.process_pointer_leave = lambda *_: self._schedule_hide()
        except Exception:
            logger.exception("failed to create temp popup")
            self._popup = None
        return self._popup

    def _show_popup(self):
        if not self.configured:
            return
        popup = self._ensure_popup()
        if popup is None:
            return
        text = format_popup(self._snap)
        popup.layout.text = text
        pad = self.popup_padding
        width = max(popup.layout.width + pad * 2, 200)
        height = max(popup.layout.height + pad * 2, 40)
        popup.width = width
        popup.height = height
        popup.x, popup.y = self._popup_xy(width, height)
        popup.place()
        popup.clear()
        popup.draw_text()
        popup.draw()
        popup.unhide()

    def _hide_popup(self):
        self._hide_timer = None
        if self._popup is not None:
            try:
                self._popup.hide()
            except Exception:
                pass

    def _schedule_hide(self):
        self._cancel_hide()
        self._hide_timer = self.timeout_add(self.hide_delay, self._hide_popup)

    def mouse_enter(self, x, y):
        self._cancel_hide()
        self._show_popup()

    def mouse_leave(self, x, y):
        self._schedule_hide()

    def button_press(self, x, y, button):
        if button == 1:
            self._cancel_hide()
            self._show_popup()
        super().button_press(x, y, button)

    def finalize(self):
        self._cancel_hide()
        if self._popup is not None:
            try:
                self._popup.kill()
            except Exception:
                pass
            self._popup = None
        super().finalize()


if __name__ == "__main__":
    print(format_plain(collect()))
