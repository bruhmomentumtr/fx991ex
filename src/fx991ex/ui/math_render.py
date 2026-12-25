"""Offline HiDPI LaTeX-to-QPixmap renderer powered by Matplotlib mathtext (zero TeX install)."""

from __future__ import annotations

import io
import re
from functools import lru_cache

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from fx991ex.ui.qt_compat import QImage, QPixmap


def _sanitize_for_mathtext(latex: str) -> str:
    """Convert SymPy LaTeX constructs into Matplotlib-mathtext-compatible LaTeX."""
    s = latex.strip()
    if not s:
        return ""

    # Convert \begin{bmatrix} ... \end{bmatrix} or \left[\begin{matrix} ... into compact readable rows
    def _matrix_to_inline(m: re.Match[str]) -> str:
        body = m.group(1).strip()
        rows = [r.strip() for r in re.split(r"\\\\", body) if r.strip()]
        row_strs = ["[" + ",\\ ".join(c.strip() for c in r.split("&")) + "]" for r in rows]
        return "\\left[" + ",\\; ".join(row_strs) + "\\right]"

    s = re.sub(
        r"\\left\[\\begin\{matrix\}(.*?)\\end\{matrix\}\\right\]",
        _matrix_to_inline,
        s,
        flags=re.DOTALL,
    )
    s = re.sub(
        r"\\begin\{[bpv]?matrix\}(.*?)\\end\{[bpv]?matrix\}",
        _matrix_to_inline,
        s,
        flags=re.DOTALL,
    )

    # Replace constructs unsupported by matplotlib mathtext
    s = re.sub(r"\\operatorname\{([^}]+)\}", r"\\mathrm{\1}", s)
    s = re.sub(r"\\text\{([^}]*)\}", r"\\mathrm{\1}", s)
    s = re.sub(r"\\textbf\{([^}]*)\}", r"\\mathbf{\1}", s)
    s = s.replace("\\qquad", "\\;\\;\\;")
    s = s.replace("\\quad", "\\;\\;")
    s = s.replace("\\longrightarrow", "\\rightarrow")
    s = s.replace("\\varnothing", "\\emptyset")
    s = s.replace("\\mathbb{R}", "\\mathrm{R}")
    s = s.replace("\\mathbb{C}", "\\mathrm{C}")
    s = s.replace("\\mathbb{Z}", "\\mathrm{Z}")
    s = s.replace("\\displaystyle", "")
    s = s.replace("\\limits", "")
    s = s.replace("\\,", "\\ ")

    # Matplotlib mathtext doesn't support \begin{cases}; convert cleanly
    if "\\begin{cases}" in s:
        s = re.sub(r"\\begin\{cases\}(.*?)\\end\{cases\}", r"\\{\1\\}", s, flags=re.DOTALL)
        s = s.replace("\\\\", ",\\; ").replace("&", "\\ ")

    return s


@lru_cache(maxsize=256)
def _render_png_bytes(latex: str, color: str, fontsize: int, dpi: int) -> bytes | None:
    cleaned = _sanitize_for_mathtext(latex)
    if not cleaned or len(cleaned) > 600:
        return None
    try:
        fig = Figure(figsize=(0.1, 0.1), dpi=dpi)
        fig.patch.set_alpha(0.0)
        canvas = FigureCanvasAgg(fig)
        txt = fig.text(0.0, 0.5, f"${cleaned}$", fontsize=fontsize, color=color, usetex=False, va="center", ha="left")
        canvas.draw()
        bbox = txt.get_window_extent(renderer=canvas.get_renderer())
        width_in = max(0.25, (bbox.width + 18) / dpi)
        height_in = max(0.28, (bbox.height + 18) / dpi)
        fig.set_size_inches(width_in, height_in)
        txt.set_position((9.0 / (width_in * dpi), 0.5))
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=dpi, transparent=True)
        return buf.getvalue()
    except Exception:
        return None


def render_latex_pixmap(latex: str, color: str = "#F1F5F9", fontsize: int = 14, dpi: int = 140) -> QPixmap | None:
    """Render LaTeX formula into a crisp transparent QPixmap, or None on fallback."""
    data = _render_png_bytes(latex, color, fontsize, dpi)
    if not data:
        return None
    img = QImage()
    if not img.loadFromData(data, "PNG"):
        return None
    pix = QPixmap.fromImage(img)
    pix.setDevicePixelRatio(1.25)
    return pix
