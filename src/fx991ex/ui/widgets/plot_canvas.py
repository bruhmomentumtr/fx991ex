"""Reusable interactive Matplotlib plot canvas supporting 2D, Polar, Parametric, 3D, Argand & Stats."""

from __future__ import annotations

import numpy as np
import sympy as sp
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure

from fx991ex.ui.qt_compat import QVBoxLayout, QWidget

from ...core.smart_solver import PlotSpec
from ..theme import get_palette

PLOT_COLORS = ["#38BDF8", "#10B981", "#F59E0B", "#F43F5E", "#A78BFA", "#FB923C"]


class MathPlotCanvas(QWidget):
    """Interactive Matplotlib canvas styled to match current Dark/Light theme."""

    def __init__(self, show_toolbar: bool = True, height: int = 320, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(height)
        self.figure = Figure(figsize=(6, 3.6), dpi=105)
        self.canvas = FigureCanvasQTAgg(self.figure)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.toolbar: NavigationToolbar2QT | None = None
        if show_toolbar:
            self.toolbar = NavigationToolbar2QT(self.canvas, self)
            layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, stretch=1)
        self._apply_figure_theme()

    def _apply_figure_theme(self) -> None:
        p = get_palette()
        self.figure.patch.set_facecolor(p.plot_bg)

    def _style_ax(self, ax, is_3d: bool = False) -> None:  # type: ignore[no-untyped-def]
        p = get_palette()
        ax.set_facecolor(p.plot_bg)
        ax.tick_params(colors=p.text_muted, labelsize=9)
        ax.xaxis.label.set_color(p.text_muted)
        ax.yaxis.label.set_color(p.text_muted)
        ax.title.set_color(p.text)
        if not is_3d:
            for spine in ax.spines.values():
                spine.set_color(p.border)
            ax.grid(True, color=p.plot_grid, linestyle="--", linewidth=0.7, alpha=0.8)
            ax.axhline(0, color=p.text_muted, linewidth=0.9, alpha=0.6)
            ax.axvline(0, color=p.text_muted, linewidth=0.9, alpha=0.6)

    def clear_plot(self) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        self.canvas.draw_idle()

    def plot_spec(self, spec: PlotSpec) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111)
        self._style_ax(ax)

        x_lo, x_hi = spec.x_range
        xs = np.linspace(x_lo, x_hi, 800)

        for idx, (expr, label) in enumerate(spec.expressions):
            color = PLOT_COLORS[idx % len(PLOT_COLORS)]
            try:
                fn = sp.lambdify(spec.var, expr, modules=["numpy"])
                ys = fn(xs)
                if np.isscalar(ys):
                    ys = np.full_like(xs, float(ys), dtype=float)
                else:
                    ys = np.asarray(ys, dtype=np.complex128)
                    mask_real = np.abs(ys.imag) < 1e-6
                    y_real = np.where(mask_real, ys.real, np.nan)
                    # Break vertical asymptotes
                    y_real = np.where(np.abs(y_real) > 1e4, np.nan, y_real)
                    diffs = np.abs(np.diff(y_real))
                    jumps = np.where(diffs > 50)[0]
                    for j in jumps:
                        y_real[j] = np.nan
                    ys = y_real

                ax.plot(xs, ys, color=color, linewidth=2.2, label=label)

                if idx == 0 and spec.shade_bounds is not None:
                    a, b = spec.shade_bounds
                    mask = (xs >= a) & (xs <= b) & np.isfinite(ys)
                    ax.fill_between(xs[mask], 0, ys[mask], color=color, alpha=0.25)
            except Exception:
                continue

        if spec.roots:
            valid_roots = [r for r in spec.roots if x_lo <= r <= x_hi]
            if valid_roots:
                ax.scatter(valid_roots, [0.0] * len(valid_roots), color="#F43F5E", zorder=6, s=46, label="Roots")

        if spec.title:
            ax.set_title(spec.title, fontsize=11, pad=8)
        if spec.expressions:
            leg = ax.legend(loc="best", frameon=True, fontsize=9)
            p = get_palette()
            leg.get_frame().set_facecolor(p.surface)
            leg.get_frame().set_edgecolor(p.border)
            for txt in leg.get_texts():
                txt.set_color(p.text)

        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_polar(self, expr: sp.Expr, var: sp.Symbol, t_min: float = 0.0, t_max: float = 2 * np.pi) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111, projection="polar")
        p = get_palette()
        ax.set_facecolor(p.plot_bg)
        ax.tick_params(colors=p.text_muted, labelsize=8)
        ax.grid(True, color=p.plot_grid, linestyle="--", alpha=0.8)
        theta = np.linspace(t_min, t_max, 800)
        fn = sp.lambdify(var, expr, modules=["numpy"])
        r = np.asarray(fn(theta), dtype=float)
        ax.plot(theta, r, color=PLOT_COLORS[0], linewidth=2.2)
        ax.set_title(f"r({var}) = {expr}", color=p.text, fontsize=11, pad=10)
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_parametric(self, x_expr: sp.Expr, y_expr: sp.Expr, var: sp.Symbol, t_min: float, t_max: float) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111)
        self._style_ax(ax)
        ts = np.linspace(t_min, t_max, 800)
        fx = sp.lambdify(var, x_expr, modules=["numpy"])
        fy = sp.lambdify(var, y_expr, modules=["numpy"])
        xs = np.asarray(fx(ts), dtype=float)
        ys = np.asarray(fy(ts), dtype=float)
        ax.plot(xs, ys, color=PLOT_COLORS[1], linewidth=2.2)
        ax.set_xlabel("x(t)")
        ax.set_ylabel("y(t)")
        ax.set_title(f"x={x_expr}, y={y_expr}", fontsize=11)
        ax.set_aspect("equal", adjustable="datalim")
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_3d_surface(self, expr: sp.Expr, x_lim: tuple[float, float] = (-5, 5), y_lim: tuple[float, float] = (-5, 5)) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111, projection="3d")
        self._style_ax(ax, is_3d=True)
        x_sym, y_sym = sp.Symbol("x"), sp.Symbol("y")
        xs = np.linspace(x_lim[0], x_lim[1], 65)
        ys = np.linspace(y_lim[0], y_lim[1], 65)
        X, Y = np.meshgrid(xs, ys)
        fn = sp.lambdify((x_sym, y_sym), expr, modules=["numpy"])
        Z = np.asarray(fn(X, Y), dtype=float)
        Z = np.where(np.isfinite(Z), Z, np.nan)
        ax.plot_surface(X, Y, Z, cmap="viridis", edgecolor="none", alpha=0.92)
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_zlabel("z")
        ax.set_title(f"z = {expr}", fontsize=11)
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_argand(self, points: list[tuple[float, float, str]]) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111)
        self._style_ax(ax)
        for idx, (re_v, im_v, label) in enumerate(points):
            c = PLOT_COLORS[idx % len(PLOT_COLORS)]
            ax.annotate(
                "",
                xy=(re_v, im_v),
                xytext=(0, 0),
                arrowprops={"arrowstyle": "->", "color": c, "lw": 2.2},
            )
            ax.scatter([re_v], [im_v], color=c, s=50, zorder=5, label=label)
        ax.set_xlabel("Re(z)")
        ax.set_ylabel("Im(z)")
        ax.set_title("Argand Complex Plane", fontsize=11)
        ax.set_aspect("equal", adjustable="datalim")
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_vectors_2d(self, u: list[float], v: list[float] | None = None) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111)
        self._style_ax(ax)
        ax.quiver(0, 0, u[0], u[1], angles="xy", scale_units="xy", scale=1, color=PLOT_COLORS[0], label="u")
        pts_x = [0, u[0]]
        pts_y = [0, u[1]]
        if v is not None:
            ax.quiver(0, 0, v[0], v[1], angles="xy", scale_units="xy", scale=1, color=PLOT_COLORS[1], label="v")
            pts_x.append(v[0])
            pts_y.append(v[1])
        pad = max(1.0, max(abs(x) for x in pts_x + pts_y) * 0.35)
        ax.set_xlim(min(pts_x) - pad, max(pts_x) + pad)
        ax.set_ylim(min(pts_y) - pad, max(pts_y) + pad)
        ax.set_aspect("equal", adjustable="box")
        ax.legend()
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_histogram(self, values: list[float], title: str = "Histogram") -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111)
        self._style_ax(ax)
        ax.hist(values, bins="auto", color=PLOT_COLORS[0], alpha=0.75, edgecolor="#0F172A")
        ax.set_title(title, fontsize=11)
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_regression(self, x_data: np.ndarray, y_data: np.ndarray, x_curve: np.ndarray, y_curve: np.ndarray, eq_label: str) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111)
        self._style_ax(ax)
        ax.scatter(x_data, y_data, color=PLOT_COLORS[2], s=48, zorder=5, label="Data")
        ax.plot(x_curve, y_curve, color=PLOT_COLORS[0], linewidth=2.3, label=eq_label)
        ax.legend(fontsize=9)
        ax.set_title("Regression Fit", fontsize=11)
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def plot_distribution(
        self,
        x_plot: np.ndarray,
        y_plot: np.ndarray,
        x_val: float,
        x_upper: float | None,
        discrete: bool,
        title: str,
    ) -> None:
        self.figure.clear()
        self._apply_figure_theme()
        ax = self.figure.add_subplot(111)
        self._style_ax(ax)
        if discrete:
            colors = [
                PLOT_COLORS[1]
                if (x_upper is not None and x_val <= x <= x_upper) or (x_upper is None and x <= x_val)
                else PLOT_COLORS[0]
                for x in x_plot
            ]
            ax.bar(x_plot, y_plot, color=colors, alpha=0.85, width=0.6)
        else:
            ax.plot(x_plot, y_plot, color=PLOT_COLORS[0], linewidth=2.2)
            if x_upper is not None:
                mask = (x_plot >= x_val) & (x_plot <= x_upper)
            else:
                mask = x_plot <= x_val
            ax.fill_between(x_plot[mask], 0, y_plot[mask], color=PLOT_COLORS[1], alpha=0.35)
        ax.set_title(title, fontsize=11)
        self.figure.tight_layout()
        self.canvas.draw_idle()
