"""Opt-in color themes for terminals and styled output.

Themes are disabled by default so chat transcripts keep emoji accents and plain
text.  `--theme <name>` (or `GENTUI_THEME`) enables ANSI styling.  Colors pick
the best supported depth automatically: 24-bit truecolor, xterm 256, 16-color
or the 8-color fallback.  `NO_COLOR` disables an environment theme.

The same role palette can feed HTML or PNG exporters: `Theme.rgb(role)` returns
the raw RGB value for a role.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping

RGB = tuple[int, int, int]

THEME_NAMES = ("midnight", "paper", "ocean", "mono")
COLOR_MODES = ("auto", "truecolor", "256", "16", "8")


@dataclass(frozen=True)
class Role:
    """One semantic style: optional RGB, optional 0-15 basic color, attributes."""

    rgb: RGB | None = None
    basic: int | None = None
    attrs: tuple[str, ...] = ()
    bg_rgb: RGB | None = None
    bg_basic: int | None = None


def _role(hex_color: str, basic: int, attrs: tuple[str, ...] = (), bg: str | None = None, bg_basic: int | None = None) -> Role:
    return Role(
        rgb=_hex(hex_color),
        basic=basic,
        attrs=attrs,
        bg_rgb=_hex(bg) if bg else None,
        bg_basic=bg_basic,
    )


def _hex(value: str) -> RGB:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def _theme(
    name: str,
    *,
    accent: tuple[str, int],
    title: tuple[str, int],
    border: tuple[str, int],
    dim: tuple[str, int],
    header: tuple[str, int],
    total: tuple[str, int, str],
    total_bg: tuple[str, int],
    up: tuple[str, int],
    down: tuple[str, int],
    neutral: tuple[str, int],
    warn: tuple[str, int],
    info: tuple[str, int],
    series: tuple[tuple[str, int], ...],
) -> "Theme":
    roles = {
        "accent": _role(accent[0], accent[1], ("1",)),
        "title": _role(title[0], title[1], ("1",)),
        "border": _role(border[0], border[1]),
        "dim": _role(dim[0], dim[1]),
        "subtitle": _role(dim[0], dim[1]),
        "header": _role(header[0], header[1], ("1",)),
        "total": _role(total[0], total[1], ("1",), bg=total[2], bg_basic=total_bg[1]),
        "total_bg": _role(header[0], header[1], (), bg=total[2], bg_basic=total_bg[1]),
        "up": _role(up[0], up[1]),
        "down": _role(down[0], down[1]),
        "neutral": _role(neutral[0], neutral[1]),
        "warn": _role(warn[0], warn[1], ("1",)),
        "info": _role(info[0], info[1], ("1",)),
        "ok": _role(up[0], up[1], ("1",)),
        "error": _role(down[0], down[1], ("1",)),
        "target": _role(warn[0], warn[1]),
    }
    series_roles = tuple(_role(color, basic, ("1",)) for color, basic in series)
    return Theme(name=name, roles=roles, series=series_roles)


def _mono_theme() -> "Theme":
    roles = {
        "accent": Role(attrs=("1",)),
        "title": Role(attrs=("1",)),
        "border": Role(),
        "dim": Role(attrs=("2",)),
        "subtitle": Role(attrs=("2",)),
        "header": Role(attrs=("1",)),
        "total": Role(attrs=("1", "7")),
        "total_bg": Role(attrs=("7",)),
        "up": Role(attrs=("1",)),
        "down": Role(attrs=("1",)),
        "neutral": Role(attrs=("2",)),
        "warn": Role(attrs=("1",)),
        "info": Role(attrs=("1",)),
        "ok": Role(attrs=("1",)),
        "error": Role(attrs=("1",)),
        "target": Role(attrs=("2",)),
    }
    series_roles = tuple(Role(attrs=("1",)) for _ in range(8))
    return Theme(name="mono", roles=roles, series=series_roles)


@dataclass(frozen=True)
class Theme:
    """A resolved theme with a color depth for ANSI output."""

    name: str
    roles: Mapping[str, Role]
    series: tuple[Role, ...]
    depth: str = "truecolor"

    def rgb(self, role: str) -> RGB | None:
        """Return the role RGB color, for HTML or PNG exporters."""
        if role == "series":  # pragma: no cover - documented convenience
            return None
        return self.roles.get(role, Role()).rgb

    def series_rgb(self, index: int) -> RGB | None:
        if not self.series:
            return None
        return self.series[index % len(self.series)].rgb

    def _sgr(self, role: Role) -> str:
        codes: list[str] = list(role.attrs)
        fg = role.rgb if self.depth in ("truecolor", "256") else None
        if self.depth == "truecolor" and role.rgb:
            codes.append("38;2;{};{};{}".format(*role.rgb))
        elif self.depth == "256" and fg:
            codes.append(f"38;5;{rgb_to_256(fg)}")
        elif role.basic is not None and self.depth in ("8", "16"):
            index = role.basic if self.depth == "16" else role.basic % 8
            codes.append(str(90 + index if index >= 8 and self.depth == "16" else 30 + index % 8))
        if self.depth == "truecolor" and role.bg_rgb:
            codes.append("48;2;{};{};{}".format(*role.bg_rgb))
        elif self.depth == "256" and role.bg_rgb:
            codes.append(f"48;5;{rgb_to_256(role.bg_rgb)}")
        elif role.bg_basic is not None and self.depth in ("8", "16"):
            index = role.bg_basic if self.depth == "16" else role.bg_basic % 8
            codes.append(str(100 + index if index >= 8 and self.depth == "16" else 40 + index % 8))
        return ";".join(codes)

    def paint(self, role_name: str, text: str) -> str:
        """Wrap text in the ANSI style for a role; no-op for empty text."""
        if not text:
            return text
        role = self.roles.get(role_name)
        if role is None:
            return text
        code = self._sgr(role)
        if not code:
            return text
        return f"\x1b[{code}m{text}\x1b[0m"

    def paint_series(self, index: int, text: str) -> str:
        if not text or not self.series:
            return text
        role = self.series[index % len(self.series)]
        code = self._sgr(role)
        if not code:
            return text
        return f"\x1b[{code}m{text}\x1b[0m"

    def paint_key(self, key: str, text: str) -> str:
        """Map a termaid styled-output key to a theme role."""
        if not text:
            return text
        if key.startswith("section:") or key.startswith("sectionfg:"):
            rest = key.split(":", 1)[1]
            number = rest.split(":", 1)[0]
            if number.isdigit():
                return self.paint_series(int(number), text)
            return text
        mapping = {
            "node": "accent",
            "label": "title",
            "bold_label": "title",
            "italic_label": "subtitle",
            "edge": "dim",
            "arrow": "accent",
            "edge_label": "subtitle",
            "subgraph": "border",
            "subgraph_label": "header",
        }
        if key.startswith("class:") or key.startswith("nodestyle:") or key.startswith("subgraphstyle:"):
            if key.endswith(":text"):
                return self.paint("title", text)
            return self.paint("accent", text)
        if key.startswith("linkstyle:"):
            return self.paint("accent", text)
        role = mapping.get(key)
        if role is None:
            return text
        return self.paint(role, text)


THEMES: dict[str, "Theme"] = {
    "midnight": _theme(
        "midnight",
        accent=("#7AA2F7", 4),
        title=("#C0CAF5", 4),
        border=("#565F89", 4),
        dim=("#7F8EA3", 8),
        header=("#7DCFFF", 6),
        total=("#C0CAF5", 4, "#24283B"),
        total_bg=("#24283B", 4),
        up=("#9ECE6A", 2),
        down=("#F7768E", 1),
        neutral=("#7F8EA3", 8),
        warn=("#E0AF68", 3),
        info=("#7DCFFF", 6),
        series=(
            ("#7AA2F7", 4),
            ("#9ECE6A", 2),
            ("#E0AF68", 3),
            ("#F7768E", 1),
            ("#BB9AF7", 5),
            ("#7DCFFF", 6),
            ("#FF9E64", 3),
            ("#73DACA", 6),
        ),
    ),
    "paper": _theme(
        "paper",
        accent=("#1F4E8C", 4),
        title=("#0F172A", 4),
        border=("#8A94A6", 8),
        dim=("#64748B", 8),
        header=("#0F766E", 6),
        total=("#0F172A", 4, "#E2E8F0"),
        total_bg=("#E2E8F0", 7),
        up=("#15803D", 2),
        down=("#DC2626", 1),
        neutral=("#64748B", 8),
        warn=("#B45309", 3),
        info=("#1D4ED8", 4),
        series=(
            ("#1D4ED8", 4),
            ("#15803D", 2),
            ("#B45309", 3),
            ("#DC2626", 1),
            ("#7C3AED", 5),
            ("#0E7490", 6),
            ("#EA580C", 3),
            ("#BE185D", 5),
        ),
    ),
    "ocean": _theme(
        "ocean",
        accent=("#38BDF8", 6),
        title=("#E0F2FE", 6),
        border=("#1E3A5F", 4),
        dim=("#64748B", 8),
        header=("#22D3EE", 6),
        total=("#E0F2FE", 6, "#0C2A44"),
        total_bg=("#0C2A44", 4),
        up=("#34D399", 2),
        down=("#FB7185", 1),
        neutral=("#94A3B8", 8),
        warn=("#FBBF24", 3),
        info=("#38BDF8", 6),
        series=(
            ("#38BDF8", 6),
            ("#34D399", 2),
            ("#FBBF24", 3),
            ("#FB7185", 1),
            ("#A78BFA", 5),
            ("#2DD4BF", 6),
            ("#FB923C", 3),
            ("#F472B6", 5),
        ),
    ),
    "mono": _mono_theme(),
}



def _nearest_cube(value: int) -> int:
    steps = (0, 95, 135, 175, 215, 255)
    return min(range(6), key=lambda index: abs(steps[index] - value))


def rgb_to_256(rgb: RGB) -> int:
    """Return the closest xterm 256-color index for an RGB triple."""
    r, g, b = rgb
    ri, gi, bi = _nearest_cube(r), _nearest_cube(g), _nearest_cube(b)
    cube_rgb = ((0, 95, 135, 175, 215, 255)[ri], (0, 95, 135, 175, 215, 255)[gi], (0, 95, 135, 175, 215, 255)[bi])
    cube_index = 16 + 36 * ri + 6 * gi + bi
    cube_distance = sum((a - b) ** 2 for a, b in zip(rgb, cube_rgb))
    average = (r + g + b) / 3
    gray_step = max(0, min(23, round((average - 8) / 10)))
    gray_value = 8 + 10 * gray_step
    gray_distance = sum((channel - gray_value) ** 2 for channel in rgb)
    if gray_distance < cube_distance:
        return 232 + gray_step
    return cube_index


def detect_depth(mode: str | None = None, env: Mapping[str, str] | None = None) -> str:
    """Pick a color depth from an explicit mode or the environment."""
    environment = os.environ if env is None else env
    if mode in ("truecolor", "256", "16", "8"):
        return mode
    colorterm = environment.get("COLORTERM", "").lower()
    if "truecolor" in colorterm or "24bit" in colorterm:
        return "truecolor"
    term = environment.get("TERM", "").lower()
    if "256color" in term:
        return "256"
    if "direct" in term:
        return "truecolor"
    return "8"


def resolve_theme(
    name: str | None,
    *,
    explicit: bool = False,
    mode: str | None = None,
    env: Mapping[str, str] | None = None,
) -> Theme | None:
    """Resolve a theme name and color depth, applying NO_COLOR rules.

    An explicit CLI theme wins over NO_COLOR.  A theme from GENTUI_THEME yields
    to NO_COLOR, matching the common CLI convention.
    """
    environment = os.environ if env is None else env
    if not name:
        return None
    if name not in THEMES:
        raise ValueError(f"unknown theme '{name}'. Choose from: {', '.join(THEME_NAMES)}")
    if not explicit and environment.get("NO_COLOR") is not None:
        return None
    base = THEMES[name]
    return Theme(name=base.name, roles=base.roles, series=base.series, depth=detect_depth(mode, environment))


def theme_from_env(
    cli_theme: str | None,
    *,
    disabled: bool = False,
    mode: str | None = None,
    env: Mapping[str, str] | None = None,
) -> Theme | None:
    """Resolve the CLI flag, --no-color and the GENTUI_THEME environment variable."""
    environment = os.environ if env is None else env
    if disabled:
        return None
    if cli_theme:
        return resolve_theme(cli_theme, explicit=True, mode=mode, env=environment)
    env_name = environment.get("GENTUI_THEME", "").strip()
    if env_name:
        return resolve_theme(env_name, explicit=False, mode=mode, env=environment)
    return None
