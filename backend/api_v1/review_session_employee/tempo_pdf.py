from __future__ import annotations

import datetime as dt
from io import BytesIO

import matplotlib

matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch, Rectangle

INK = "#1b2a4a"
ACCENT = "#e4572e"
TEAL = "#17a2b8"
GREEN = "#2bae66"
MUTED = "#8a93a6"
PAPER = "#f7f6f2"
PANEL = "#ffffff"
BORDER = "#d8dbe2"

A4_LANDSCAPE = (11.69, 8.27)
FONT = "DejaVu Sans"


def _card(fig, x, y, w, h):
    fig.patches.append(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            transform=fig.transFigure,
            boxstyle="round,pad=0.0,rounding_size=0.008",
            linewidth=0.8,
            edgecolor=BORDER,
            facecolor=PANEL,
            zorder=0,
            mutation_aspect=A4_LANDSCAPE[0] / A4_LANDSCAPE[1],
        )
    )


def _lift(ax):
    ax.set_zorder(2)
    ax.patch.set_alpha(0)
    return ax


def _text(fig, x, y, s, size, color=INK, weight="normal", va="top"):
    fig.text(
        x,
        y,
        s,
        fontsize=size,
        color=color,
        fontweight=weight,
        va=va,
        ha="left",
        fontfamily=FONT,
        zorder=4,
    )


def _field(fig, x, y, label, value, wrap_chars=26, max_lines=None):
    _text(fig, x, y, label, 7.5, MUTED, va="top")
    text = _wrap(value, wrap_chars) if value else "-"
    if max_lines is not None:
        text = _clamp_lines(text, max_lines)
    fig.text(
        x,
        y - 0.020,
        text,
        fontsize=8.5,
        color=INK,
        va="top",
        ha="left",
        fontfamily=FONT,
        linespacing=1.2,
        zorder=4,
    )
    return text.count("\n") + 1


def _wrap(text, width_chars):
    import textwrap

    out = []
    for para in str(text).split("\n"):
        if not para.strip():
            out.append("")
            continue
        out.extend(textwrap.wrap(para, width=max(20, width_chars)) or [""])
    return "\n".join(out)


def _clamp_lines(text, max_lines):
    lines = str(text).split("\n")
    if len(lines) <= max_lines:
        return text
    return "\n".join(lines[:max_lines] + ["..."])


PAGE_H_IN = A4_LANDSCAPE[1]


def _line_frac(size, linespacing=1.4):
    return size * linespacing / (PAGE_H_IN * 72)


def _wrap_lines(text, width_chars):
    return _wrap(text or "-", width_chars).split("\n")


class _Line:
    __slots__ = ("color", "indent", "keep_with_next", "ls", "size", "text", "weight")

    def __init__(
        self,
        text,
        size,
        color=INK,
        weight="normal",
        indent=0.0,
        ls=1.4,
        keep_with_next=False,
    ):
        self.text = text
        self.size = size
        self.color = color
        self.weight = weight
        self.indent = indent
        self.ls = ls
        self.keep_with_next = keep_with_next

    @property
    def h(self):
        return _line_frac(self.size, self.ls)


class _Block:
    GAP = 0.02

    def __init__(self, lines, header_lines=None):
        self.lines = lines
        self.header_lines = header_lines or []

    @property
    def height(self):
        return sum(ln.h for ln in self.header_lines) + sum(ln.h for ln in self.lines)

    def _make(self, body_lines):
        return _Block(body_lines, header_lines=self.header_lines)

    def split(self, avail):
        header_h = sum(ln.h for ln in self.header_lines)
        used = header_h
        cut = 0
        n = len(self.lines)
        while cut < n:
            j = cut
            run = 0.0
            while j < n and self.lines[j].keep_with_next:
                run += self.lines[j].h
                j += 1
            if j < n:
                run += self.lines[j].h
                j += 1
            if used + run <= avail:
                used += run
                cut = j
            else:
                break
        if cut >= n:
            return self, None
        if cut == 0:
            return None, self
        return self._make(self.lines[:cut]), self._make(self.lines[cut:])

    def draw(self, fig, x, top, w):
        y = top
        for ln in list(self.header_lines) + list(self.lines):
            fig.text(
                x + ln.indent,
                y,
                ln.text,
                fontsize=ln.size,
                color=ln.color,
                fontweight=ln.weight,
                va="top",
                ha="left",
                fontfamily=FONT,
                zorder=4,
            )
            y -= ln.h


def _heading_lines(title, color, size=9):
    return [_Line(title, size, color, "bold", ls=1.2), _Line("", 4)]


def _titled_block(title, body, width_chars, color=INK):
    lines = [_Line(ln, 8) for ln in _wrap_lines(body, width_chars)]
    return _Block(lines, header_lines=_heading_lines(title, color))


def _idp_block(title, missions, width_chars, kpi_label=None):
    body = []
    for i, m in enumerate(missions or [], start=1):
        text = m.get("text") if isinstance(m, dict) else str(m)
        for ln in _wrap_lines(f"{i}. {text}", width_chars):
            body.append(_Line(ln, 8))
        kpi = m.get("kpi") if isinstance(m, dict) else None
        if kpi:
            label = f"{kpi_label}: " if kpi_label else "KPI: "
            for j, ln in enumerate(_wrap_lines(f"{label}{kpi}", width_chars)):
                body.append(_Line(ln, 7.5, MUTED, indent=0.006))
        name = m.get("name") if isinstance(m, dict) else None
        color = m.get("color") if isinstance(m, dict) else None
        if name:
            body.append(_Line(f"-> {name}", 7.5, color or ACCENT, "bold", indent=0.006))
    if not body:
        body.append(_Line("-", 8))
    return _Block(body, header_lines=_heading_lines(title, ACCENT))


def _summary_block(title, items, width_chars):
    body = []
    for it in items or []:
        name = (it.get("name") if isinstance(it, dict) else None) or "-"
        color = (it.get("color") if isinstance(it, dict) else None) or ACCENT
        name_lines = _wrap_lines(name, width_chars)
        for k, ln in enumerate(name_lines):
            body.append(_Line(ln, 8, color, "bold", keep_with_next=True))
        comments = it.get("comments") if isinstance(it, dict) else None
        for c in comments or []:
            if str(c).strip():
                for ln in _wrap_lines(f"- {c}", width_chars):
                    body.append(_Line(ln, 7.5, indent=0.006))
        body.append(_Line("", 4))
    if not body:
        body.append(_Line("-", 8))
    return _Block(body, header_lines=_heading_lines(title, ACCENT))


def _req_block(n, text, facts, width_chars):
    header = [_Line(ln, 8.5, INK, "bold", ls=1.25) for ln in _wrap_lines(f"{n}. {text or '-'}", width_chars)]
    header.append(_Line("", 3))
    body = [_Line(ln, 7.5, ls=1.3) for ln in _wrap_lines(facts, width_chars)]
    return _Block(body, header_lines=header)


def _pack_one_page(columns, col_xs, top, bottom, pad=0.013):
    placements = []
    col_bottoms = []
    for ci, blocks in enumerate(columns):
        y = top
        while blocks:
            blk = blocks[0]
            avail = (y - pad) - bottom
            if blk.height <= avail:
                placements.append((blk, ci, col_xs[ci] + pad, y - pad))
                y -= pad + blk.height + blk.GAP
                blocks.pop(0)
                continue
            head, tail = blk.split(avail)
            if head is None:
                if abs(y - top) < 1e-9:
                    head, tail = blk.split(top - bottom - pad)
                    if head is None:
                        head, tail = blk, None
                else:
                    break
            placements.append((head, ci, col_xs[ci] + pad, y - pad))
            y -= pad + head.height
            if tail is None:
                blocks.pop(0)
            else:
                blocks[0] = tail
            break
        col_bottoms.append(min(y, top))
    return placements, col_bottoms


def _header(fig, title):
    fig.patches.append(
        Rectangle(
            (0, 0.945),
            1,
            0.055,
            transform=fig.transFigure,
            facecolor=INK,
            zorder=5,
            linewidth=0,
        )
    )
    fig.patches.append(
        Rectangle(
            (0, 0.943),
            1,
            0.003,
            transform=fig.transFigure,
            facecolor=ACCENT,
            zorder=6,
            linewidth=0,
        )
    )
    fig.text(
        0.035,
        0.9725,
        title,
        color="white",
        fontsize=15,
        fontweight="bold",
        va="center",
        fontfamily=FONT,
        zorder=7,
    )
    fig.text(
        0.965,
        0.9725,
        "TEMPO",
        color="#aeb7cc",
        fontsize=11,
        fontweight="bold",
        ha="right",
        va="center",
        fontfamily=FONT,
        zorder=7,
    )
    fig.text(
        0.035,
        0.02,
        f"{dt.date.today():%d.%m.%Y}",
        color=MUTED,
        fontsize=7.5,
        fontfamily=FONT,
    )


def _photo(fig, x, y, w, h, photo_bytes, placeholder="PHOTO"):
    _card(fig, x, y, w, h)
    if photo_bytes:
        try:
            from PIL import Image

            img = Image.open(BytesIO(photo_bytes))
            ax = _lift(fig.add_axes([x + 0.005, y + 0.008, w - 0.01, h - 0.016]))
            ax.imshow(img)
            ax.axis("off")
            return
        except Exception:
            pass
    fig.text(
        x + w / 2,
        y + h / 2,
        placeholder,
        color=MUTED,
        fontsize=9,
        ha="center",
        va="center",
        fontfamily=FONT,
    )


def _competence_chart(fig, x, y, w, h, competences, max_grade, title):
    _card(fig, x, y, w, h)
    fig.text(
        x + 0.012,
        y + h - 0.018,
        title,
        color=INK,
        fontsize=9,
        fontweight="bold",
        va="top",
        fontfamily=FONT,
        zorder=2,
    )
    if not competences:
        fig.text(
            x + w / 2,
            y + h / 2,
            "-",
            color=MUTED,
            fontsize=10,
            ha="center",
            va="center",
            fontfamily=FONT,
        )
        return
    ax = _lift(fig.add_axes([x + 0.105, y + 0.02, w - 0.12, h - 0.07]))
    names = ["\n".join(_wrap(c[0], 16).split("\n")[:2]) for c in competences]
    scores = [c[1] for c in competences]
    fallback = [ACCENT, TEAL, GREEN, "#f3a712", "#7b4dbb"]
    bar_colors = [c[2] if len(c) > 2 and c[2] else fallback[i % len(fallback)] for i, c in enumerate(competences)]
    ypos = range(len(scores))
    ax.barh(list(ypos), scores, color=bar_colors, height=0.6, zorder=3)
    for i, s in enumerate(scores):
        label = f"{float(s):.2f}"
        ax.text(
            s + 0.06,
            i,
            label,
            va="center",
            ha="left",
            fontsize=7.5,
            color=INK,
            fontfamily=FONT,
        )
    ax.set_xlim(0, max_grade)
    ax.set_yticks(list(ypos))
    ax.set_yticklabels(names, fontsize=7.5, fontfamily=FONT, color=INK)
    ax.invert_yaxis()
    n_half = max_grade * 2
    ticks = [t / 2 for t in range(n_half + 1)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t:g}" for t in ticks])
    ax.tick_params(length=0, labelsize=6, colors=MUTED)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(BORDER)
    ax.grid(axis="x", color="#eceef3", linewidth=0.8)
    ax.set_axisbelow(True)


def _new_page() -> Figure:
    fig = Figure(figsize=A4_LANDSCAPE, facecolor=PAPER)
    fig.patches.append(
        Rectangle(
            (0, 0),
            1,
            1,
            transform=fig.transFigure,
            facecolor=PAPER,
            zorder=-10,
            linewidth=0,
        )
    )
    return fig


_COLS_X = [0.025, 0.343, 0.661]
_COL_W = 0.31
_COL_INNER_CHARS = int((_COL_W - 0.026) * 165)
_PAGE_BOTTOM = 0.045


def _identity_band(fig, data) -> float:
    L = data.get("labels", {})
    g = data.get
    _header(fig, g("full_name") or "-")
    _photo(fig, 0.025, 0.70, 0.11, 0.205, g("photo"), L.get("photo_placeholder") or "PHOTO")

    col1_x, col2_x = 0.15, 0.37
    proposed = g("proposed_level")
    if proposed and g("proposed_level_status"):
        proposed = f"{proposed} ({g('proposed_level_status')})"
    rows = [
        (
            L.get("birth_age"),
            _join(g("birth_date"), g("age"), " - "),
            L.get("marital_children"),
            g("marital_status"),
        ),
        (L.get("children"), g("children"), L.get("tenure"), g("tenure")),
        (L.get("position"), g("position"), L.get("languages"), g("lang_level")),
        (
            L.get("education"),
            g("education"),
            L.get("current_level"),
            g("current_level"),
        ),
        (L.get("proposed_level"), proposed, None, None),
    ]
    ry = 0.90
    for l1, v1, l2, v2 in rows:
        n1 = _field(fig, col1_x, ry, l1, v1, wrap_chars=26) if l1 else 1
        n2 = _field(fig, col2_x, ry, l2, v2, wrap_chars=26) if l2 else 1
        ry -= 0.020 + max(n1, n2) * 0.018

    n = _field(
        fig,
        col1_x,
        ry,
        L.get("talent_status_period"),
        g("talent_levels"),
        wrap_chars=110,
    )
    ry -= 0.020 + n * 0.018

    _competence_chart(
        fig,
        0.61,
        0.66,
        0.365,
        0.265,
        g("competences") or [],
        g("max_grade") or 4,
        L.get("competence_level", "-"),
    )
    return min(ry, 0.66) - 0.01


_BAND_BOTTOM = 0.60
_CONT_TOP = 0.90

_FULL_X = [0.025]
_FULL_W = 0.95
_FULL_INNER_CHARS = int((_FULL_W - 0.026) * 165)


def _page1_columns(data: dict) -> list[list[_Block]]:
    L = data.get("labels", {})
    g = data.get
    c = _COL_INNER_CHARS
    return [
        [
            _titled_block(L.get("results"), g("results_achievements"), c, INK),
            _titled_block(L.get("not_achieved"), g("not_achieved"), c, INK),
            _idp_block(L.get("idp"), g("idp_missions") or [], c, L.get("kpi")),
        ],
        [
            _summary_block(L.get("strengths"), g("strengths_items") or [], c),
            _summary_block(L.get("development"), g("development_items") or [], c),
        ],
        [
            _titled_block(L.get("training"), g("training_done"), c, INK),
            _titled_block(L.get("employee_feedback"), g("employee_feedback"), c, INK),
            _titled_block(L.get("manager_feedback"), g("manager_feedback"), c, INK),
        ],
    ]


def _req_blocks(data: dict) -> list[_Block]:
    reqs = data.get("level_requirements") or []
    return [_req_block(i, r.get("text"), r.get("facts"), _FULL_INNER_CHARS) for i, r in enumerate(reqs, start=1)]


def _spread(blocks: list[_Block], n: int) -> list[list[_Block]]:
    cols: list[list[_Block]] = [[] for _ in range(n)]
    heights = [0.0] * n
    for blk in blocks:
        i = heights.index(min(heights))
        cols[i].append(blk)
        heights[i] += blk.height + blk.GAP
    return cols


def _draw_flow_page(columns, top, draw_chrome, col_xs, col_w) -> tuple[Figure, bool]:
    fig = _new_page()
    override = draw_chrome(fig)
    if isinstance(override, (int, float)):
        top = override
    placements, _ = _pack_one_page(columns, col_xs, top, _PAGE_BOTTOM)
    used = {ci for _, ci, _, _ in placements}
    for ci, cx in enumerate(col_xs):
        if ci in used:
            _card(fig, cx, _PAGE_BOTTOM - 0.012, col_w, top - _PAGE_BOTTOM + 0.018)
    for blk, ci, x, btop in placements:
        blk.draw(fig, x, btop, col_w - 0.026)
    more = any(col for col in columns)
    return fig, more


def _render_flow(columns, first_top, first_chrome, cont_chrome, col_xs=_COLS_X, col_w=_COL_W) -> list[Figure]:
    figs = []
    fig, more = _draw_flow_page(columns, first_top, first_chrome, col_xs, col_w)
    figs.append(fig)
    while more:
        leftover = [blk for col in columns for blk in col]
        columns = _spread(leftover, len(col_xs))
        fig, more = _draw_flow_page(columns, _CONT_TOP, cont_chrome, col_xs, col_w)
        figs.append(fig)
    return figs


def _pages(data: dict) -> list[Figure]:
    name = data.get("full_name") or "-"
    pages = _render_flow(
        _page1_columns(data),
        first_top=_BAND_BOTTOM,
        first_chrome=lambda fig: _identity_band(fig, data),
        cont_chrome=lambda fig: _header(fig, name),
    )

    reqs = _req_blocks(data)
    if data.get("has_level_registration") or reqs:
        L = data.get("labels", {})
        proposed = data.get("proposed_level")
        title = L.get("level_requirements", "Level requirements")
        if proposed:
            title = f"{title}: {proposed}"
        chrome = lambda fig: _header(fig, title)  # noqa: E731
        if not reqs:
            fig = _new_page()
            chrome(fig)
            fig.text(
                0.5,
                0.5,
                "-",
                color=MUTED,
                fontsize=12,
                ha="center",
                va="center",
                fontfamily=FONT,
            )
            pages.append(fig)
        else:
            pages += _render_flow(
                [list(reqs)],
                first_top=_CONT_TOP,
                first_chrome=chrome,
                cont_chrome=chrome,
                col_xs=_FULL_X,
                col_w=_FULL_W,
            )
    return pages


def build_tempo_pdf(data: dict) -> bytes:
    buf = BytesIO()
    with PdfPages(buf) as pdf:
        for fig in _pages(data):
            pdf.savefig(fig)
    buf.seek(0)
    return buf.read()


def render_tempo_png(data: dict, dpi: int = 150) -> bytes:
    from PIL import Image

    imgs = []
    for fig in _pages(data):
        b = BytesIO()
        fig.savefig(b, format="png", dpi=dpi)
        b.seek(0)
        imgs.append(Image.open(b).convert("RGB"))

    if len(imgs) == 1:
        out = BytesIO()
        imgs[0].save(out, format="PNG")
        return out.getvalue()

    width = max(im.width for im in imgs)
    gap = 16
    height = sum(im.height for im in imgs) + gap * (len(imgs) - 1)
    canvas = Image.new("RGB", (width, height), (231, 233, 239))
    y = 0
    for im in imgs:
        canvas.paste(im, (0, y))
        y += im.height + gap
    out = BytesIO()
    canvas.save(out, format="PNG")
    return out.getvalue()


def _join(a, b, sep) -> str | None:
    parts = [str(x) for x in (a, b) if x not in (None, "")]
    return sep.join(parts) if parts else None
