"""The animation for the blog post content/blog/spectral-graph-merging/.

Paper: "Spectral Graph Merging (SGM): Weight-Space Graph Signal Processing for
Multi-Resolution Model Merging" (ICLR 2027).

One scene tells the whole story, in the order of the paper's Section 3:
destructive interference, the weight matrix as a bipartite graph (Eq. 1), the
graph-wavelet bands (Eq. 2), band-dependent fusion (Eq. 3), and the inverse
transform with energy rescaling (Eqs. 4 and 5). The matrices are small toy ones,
but the operations are the paper's, and the equations on screen are written as
in the paper.

Equations are typeset with ziamath (pure Python, bundled STIX Two Math font), so
no LaTeX installation is needed.

Render with:  uv run python render.py spectral-graph-merging
"""

import hashlib
from pathlib import Path

import numpy as np
import ziamath as zm
from manim import *

# ---------------------------------------------------------------- style
BG = "#0F1426"
INK = "#E8ECF7"
MUTED = "#9AA3BD"
ACCENT = "#8FA4FF"
GRID = "#2A3250"
POS = "#7FB2FF"
NEG = "#FF8A8A"
TASKS = {"Math": "#F5B84B", "Code": "#4FD1C5", "Safety": "#F28CB1"}
BANDS = ["#8FA4FF", "#B794F6", "#F6AD55", "#F56565"]
KERNELS = ["#E8ECF7", "#C3C9DB", "#9AA3BD", "#717A96"]   # filter-bank curves, by kernel index
FONT = "Avenir Next"

config.background_color = BG
Text.set_default(font=FONT, color=INK)

zm.config.svg2 = False          # plain <path> glyphs, which Manim's SVG reader handles
TEX_CACHE = Path(__file__).resolve().parents[2] / "media" / "tex"


def label(text, size=26, color=INK, **kw):
    return Text(text, font_size=size, color=color, **kw)


def caption(text):
    return label(text, size=24, color=MUTED).to_edge(DOWN, buff=0.45)


def toy_note():
    return label("toy example", size=18, color=MUTED).to_corner(UR, buff=0.3)


def eq(tex, size=30, color=INK, tag=None, max_width=12.5):
    """A typeset equation; `tag` adds the paper's equation number on the right."""
    TEX_CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{tex}|{size}|{color}".encode()).hexdigest()[:16]
    path = TEX_CACHE / f"{key}.svg"
    if not path.exists():
        path.write_text(zm.Latex(tex, size=size * 2, color=color).svg())
    m = SVGMobject(str(path), height=None).scale(0.0064)
    if m.width > max_width:
        m.scale_to_fit_width(max_width)
    if tag:
        t = label(f"({tag})", 20, MUTED).next_to(m, RIGHT, buff=0.5)
        return VGroup(m, t)
    return m


def heatmap(M, cell=0.42, vmax=None, gap=0.04):
    """A matrix as a grid of squares: blue for positive, red for negative."""
    vmax = vmax or np.abs(M).max()
    g = VGroup()
    for r in range(M.shape[0]):
        for c in range(M.shape[1]):
            v = M[r, c]
            sq = Square(cell, stroke_width=0)
            sq.set_fill(POS if v >= 0 else NEG, opacity=0.12 + 0.88 * min(abs(v) / vmax, 1))
            sq.move_to([c * (cell + gap), -r * (cell + gap), 0])
            g.add(sq)
    return g.center()


def bars(values, color, width=0.16, gap=0.06, scale=0.9, faded=None):
    """A signal as up/down bars around a baseline."""
    g = VGroup()
    base = Line(LEFT * 0.1, RIGHT * (len(values) * (width + gap)), stroke_width=1, color=GRID)
    for k, v in enumerate(values):
        h = max(abs(v) * scale, 0.02)
        r = Rectangle(width=width, height=h, stroke_width=0)
        r.set_fill(color, opacity=0.25 if faded is not None and faded[k] else 1)
        r.move_to([k * (width + gap) + width / 2, (h / 2) * np.sign(v or 1), 0])
        g.add(r)
    return VGroup(base, g)


def bipartite_laplacian(tau):
    """Symmetric normalized Laplacian of A = [[0, tau], [tau^T, 0]] (Eq. 1)."""
    tau = tau / (np.linalg.norm(tau, axis=1, keepdims=True) + 1e-8)  # row-normalized
    d_out, d_in = tau.shape
    A = np.zeros((d_out + d_in, d_out + d_in))
    A[:d_out, d_out:] = tau
    A[d_out:, :d_out] = tau.T
    deg = np.abs(A).sum(1)
    Dm = np.diag(1 / np.sqrt(deg + 1e-12))
    return np.eye(len(A)) - Dm @ np.abs(A) @ Dm


def filter_bank(lam, J=4, lam_max=2.0, by_frequency=True):
    """Graph-wavelet kernels of Appendix A.5, normalized to a partition of unity.
    By default returned in low-to-high frequency order (the paper's band labels);
    by_frequency=False keeps the kernel index j of the formulas."""
    lam = np.maximum(lam, 1e-6)
    raw = [np.exp(-lam / lam_max)]
    for j in range(1, J):
        s = 2.0 ** j
        raw.append(np.exp(-0.5 * np.log(lam * s) ** 2))
    raw = np.array(raw)
    g = raw / np.sqrt((raw ** 2).sum(0))
    if not by_frequency:
        return g
    centre = (g ** 2 * lam).sum(1) / (g ** 2).sum(1)
    return g[np.argsort(centre)]


# ======================================================================
class SpectralGraphMerging(Scene):
    """The whole method in one video, about a minute and a half long."""

    def construct(self):
        self.intro()
        self.interference()
        self.weights_as_graph()
        self.wavelet_bands()
        self.band_fusion()
        self.reconstruction()
        self.outro()

    # ------------------------------------------------------------ helpers
    def wipe(self):
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.6)

    def heading(self, text):
        t = label(text, 34).to_edge(UP, buff=0.45)
        self.play(FadeIn(t), run_time=0.6)
        return t

    def say(self, old, text, wait=1.6):
        new = caption(text)
        self.play(ReplacementTransform(old, new) if old else FadeIn(new))
        self.wait(wait)
        return new

    # ------------------------------------------------------------ parts
    def intro(self):
        name = label("Spectral Graph Merging (SGM)", 46)
        sub = label("Weight-Space Graph Signal Processing for Multi-Resolution Model Merging", 24, MUTED)
        venue = label("ICLR 2027", 22, ACCENT)
        VGroup(name, sub, venue).arrange(DOWN, buff=0.35)
        self.play(FadeIn(name, shift=UP * 0.2), FadeIn(sub), FadeIn(venue))
        self.wait(2)
        self.wipe()

    def interference(self):
        rng = np.random.default_rng(3)
        shared = rng.normal(0, 0.6, (5, 5))
        taus = {k: shared + rng.normal(0, 1.1, (5, 5)) for k in TASKS}
        vmax = max(np.abs(t).max() for t in taus.values())

        self.heading("The problem: destructive interference")
        tv = eq(r"\tau_i = W_i - W_{\mathrm{base}}", 30, ACCENT).next_to(UP * 2.6, DOWN, buff=0.2)
        self.play(FadeIn(tv), FadeIn(toy_note()))

        grids = VGroup()
        for name, t in taus.items():
            hm = heatmap(t, cell=0.34, vmax=vmax)
            grids.add(VGroup(hm, label(name, 22, TASKS[name]).next_to(hm, UP, buff=0.18)))
        merged = sum(taus.values())
        hm_m = heatmap(merged, cell=0.34, vmax=np.abs(merged).max())
        merged_g = VGroup(hm_m, eq(r"\sum_i \tau_i", 24, ACCENT).next_to(hm_m, UP, buff=0.18))
        row = VGroup(*grids, merged_g).arrange(RIGHT, buff=0.75).shift(DOWN * 0.35)
        ops = VGroup(*[label(s, 34, MUTED).move_to((row[i].get_right() + row[i + 1].get_left()) / 2)
                       for i, s in enumerate(["+", "+", "="])])

        self.play(LaggedStart(*[FadeIn(g, shift=UP * 0.2) for g in grids], lag_ratio=0.2))
        self.play(FadeIn(ops), TransformFromCopy(VGroup(*[g[0] for g in grids]), hm_m), FadeIn(merged_g[1]))

        signs = np.sign(np.stack(list(taus.values())))
        conflict = ~(np.all(signs > 0, 0) | np.all(signs < 0, 0))
        boxes = VGroup(*[SurroundingRectangle(hm_m[r * 5 + c], color=YELLOW, buff=0.02, stroke_width=2.5)
                         for r in range(5) for c in range(5) if conflict[r, c]])
        self.play(Create(boxes))
        cap = self.say(None, "Where experts disagree in sign, their updates cancel each other out")
        self.say(cap, "Which parts can be shared, and which collide?  SGM looks in a graph spectrum", 2)
        self.wipe()

    def weights_as_graph(self):
        rng = np.random.default_rng(7)
        d_out, d_in = 4, 3
        tau = rng.normal(0, 1, (d_out, d_in))
        vmax = np.abs(tau).max()

        self.heading("A weight matrix is a bipartite graph")
        self.play(FadeIn(toy_note()), run_time=0.3)
        hm = heatmap(tau, cell=0.6, vmax=vmax).shift(LEFT * 4 + UP * 0.2)
        hm_t = eq(r"\tau_i", 30, ACCENT).next_to(hm, UP, buff=0.3)
        row_t = label("outputs v", 20, MUTED).rotate(PI / 2).next_to(hm, LEFT, buff=0.2)
        col_t = label("inputs u", 20, MUTED).next_to(hm, DOWN, buff=0.2)
        self.play(FadeIn(hm), FadeIn(hm_t), FadeIn(row_t), FadeIn(col_t))

        ins = VGroup(*[Dot(radius=0.13, color=INK) for _ in range(d_in)]).arrange(DOWN, buff=0.9)
        outs = VGroup(*[Dot(radius=0.13, color=INK) for _ in range(d_out)]).arrange(DOWN, buff=0.65)
        ins.move_to(RIGHT * 1.2 + UP * 0.2)
        outs.move_to(RIGHT * 4.6 + UP * 0.2)
        in_l = label("input neurons", 20, MUTED).next_to(ins, UP, buff=0.35)
        out_l = label("output neurons", 20, MUTED).next_to(outs, UP, buff=0.35)
        self.play(FadeIn(ins), FadeIn(outs), FadeIn(in_l), FadeIn(out_l), run_time=0.7)

        edges = VGroup()
        for v in range(d_out):
            for u in range(d_in):
                w = tau[v, u]
                e = Line(ins[u].get_center(), outs[v].get_center(),
                         stroke_width=1 + 6 * abs(w) / vmax, color=POS if w >= 0 else NEG)
                e.set_opacity(0.35 + 0.65 * abs(w) / vmax)
                edges.add(e)
        cap = caption("Entry (v, u) of τ is the weight of the edge from input neuron u to output neuron v")
        self.play(FadeIn(cap), LaggedStart(*[TransformFromCopy(hm[k], edges[k]) for k in range(len(edges))],
                                            lag_ratio=0.08), run_time=2.2)
        self.bring_to_front(ins, outs)
        self.wait(1.2)

        # Lift to the symmetric block signal, then the shared graph (Eq. 1) and its Laplacian
        self.play(FadeOut(VGroup(hm, hm_t, row_t, col_t, ins, outs, edges, in_l, out_l)))
        lift = eq(r"X_i = \begin{bmatrix} 0 & \tau_i \\ \tau_i^{\top} & 0 \end{bmatrix}", 32)
        adj = eq(r"A = \begin{bmatrix} 0 & \bar{\tau} \\ \bar{\tau}^{\top} & 0 \end{bmatrix}", 32, ACCENT, tag=1)
        lap = eq(r"L = I - D^{-1/2}\,|A|\,D^{-1/2}, \qquad D_{ii} = \sum_j |A_{ij}|", 30, ACCENT)
        lift.move_to(LEFT * 3.6 + DOWN * 0.1)
        VGroup(adj, lap).arrange(DOWN, buff=0.5).move_to(RIGHT * 2.4 + DOWN * 0.1)
        cap = self.say(cap, "Each expert's update becomes a signal on an undirected graph", 0.3)
        self.play(FadeIn(lift, shift=UP * 0.15))
        self.wait(1.2)
        cap = self.say(cap, "One graph, from the normalized mean task vector, is shared by all experts", 0.3)
        self.play(FadeIn(adj, shift=UP * 0.15))
        self.play(FadeIn(lap, shift=UP * 0.15))
        self.wait(2.2)
        self.wipe()

    def wavelet_bands(self):
        self.heading("Splitting each update into frequency bands")

        # Filter bank, formulas from Appendix A.5 (J = 4 bands). Curves are coloured by
        # kernel: after normalization the exp kernel is 1 at λ = 0 but also dominates at
        # high λ, so the paper orders bands by frequency content instead.
        ax = Axes(x_range=[0, 2, 0.5], y_range=[0, 1.1, 0.5], x_length=5.6, y_length=2.2,
                  axis_config={"color": MUTED, "stroke_width": 2}, tips=False).move_to(LEFT * 3.3 + UP * 0.25)
        xl = label("eigenvalue λ of L", 20, MUTED).next_to(ax, DOWN, buff=0.12)
        yl = eq(r"|g_j(\lambda)|", 22, MUTED).next_to(ax, LEFT, buff=0.1).shift(UP * 0.9)
        self.play(Create(ax), FadeIn(xl), FadeIn(yl), run_time=0.8)
        lam = np.linspace(0.002, 2, 400)
        g = filter_bank(lam, by_frequency=False)
        curves = VGroup(*[ax.plot_line_graph(lam, g[j], add_vertex_dots=False, line_color=KERNELS[j],
                                             stroke_width=4) for j in range(4)])
        unity = DashedLine(ax.c2p(0, 1), ax.c2p(2, 1), color=MUTED, stroke_width=2)
        pou = eq(r"\sum_{j=0}^{J-1} |g_j(\lambda)|^2 = 1", 22, MUTED).next_to(ax, UP, buff=0.15)
        cap = caption("A bank of graph-wavelet kernels; their energies sum to one, so nothing is lost")
        self.play(LaggedStart(*[Create(c) for c in curves], lag_ratio=0.3), Create(unity),
                  FadeIn(pou), FadeIn(cap), run_time=2)
        self.wait(0.8)

        cheb = eq(r"\Phi_{i,j} \approx \sum_{k=0}^{M} c_{j,k}\, T_k(\tilde{L})\, X_i, \qquad "
                  r"\tilde{L} = \frac{2}{\lambda_{\max}} L - I", 28, ACCENT, tag=2, max_width=11)
        cheb.next_to(cap, UP, buff=0.4)
        cap = self.say(cap, "Each band is computed with Chebyshev polynomials: no eigendecomposition", 0.2)
        self.play(FadeIn(cheb, shift=UP * 0.15))
        self.wait(1.2)

        # Decompose three toy experts on a toy bipartite graph (exact here; SGM uses
        # an order-20 Chebyshev approximation)
        rng = np.random.default_rng(11)
        d_out, d_in = 5, 4
        shared = rng.normal(0, 1, (d_out, d_in))
        taus = [shared + rng.normal(0, 0.9, (d_out, d_in)) for _ in TASKS]
        L = bipartite_laplacian(np.mean(taus, 0))
        w, U = np.linalg.eigh(L)
        gw = filter_bank(np.clip(w, 0, 2))

        def bands_of(t):
            X = np.zeros((d_out + d_in,) * 2)
            X[:d_out, d_out:] = t
            X[d_out:, :d_out] = t.T
            return [(U @ np.diag(gw[j]) @ U.T @ X)[:d_out, d_out:].ravel() for j in range(4)]

        comps = [bands_of(t) for t in taus]
        scale = 0.42 / max(np.abs(c).max() for cs in comps for c in cs)
        right = VGroup()
        for j in range(4):
            row = VGroup(*[bars(comps[k][j] * scale / 0.9, TASKS[n], width=0.045, gap=0.02)
                           for k, n in enumerate(TASKS)])
            for r in row[1:]:
                r.move_to(row[0])
            row.set_opacity(0.85)
            right.add(VGroup(eq(rf"\Phi_{{i,{j}}}", 22, BANDS[j]), row).arrange(RIGHT, buff=0.3))
        right.arrange(DOWN, buff=0.22, aligned_edge=LEFT).move_to(RIGHT * 3.6 + UP * 0.25)
        who = VGroup(*[label(n, 18, c) for n, c in TASKS.items()]).arrange(RIGHT, buff=0.3)
        who.next_to(right, UP, buff=0.2)
        self.play(FadeIn(toy_note()), FadeIn(who),
                  LaggedStart(*[FadeIn(r, shift=LEFT * 0.2) for r in right], lag_ratio=0.25), run_time=1.6)
        cap = self.say(cap, "Three experts on the same graph, overlaid band by band", 1.4)
        self.say(cap, "In real models, experts agree most in the low band; conflicts sit in the higher bands", 2.4)
        self.wipe()

    def band_fusion(self):
        self.heading("Merging band by band")
        self.play(FadeIn(toy_note()), run_time=0.3)

        rng = np.random.default_rng(5)
        n = 14
        shared = rng.normal(0, 0.5, n)
        low = [shared + rng.normal(0, 0.12, n) for _ in TASKS]
        high = [rng.normal(0, 0.55, n) * (rng.random(n) < 0.7) for _ in TASKS]

        def block(vals, x, tex):
            rows = VGroup(*[bars(v, c, width=0.13, gap=0.05, scale=0.38) for v, c in zip(vals, TASKS.values())])
            rows.arrange(DOWN, buff=0.14)
            t = eq(tex, 22).next_to(rows, UP, buff=0.2)
            return VGroup(t, rows).move_to([x, 1.55, 0])

        left = block(low, -3.4, r"j = 0 \;\; \mathrm{(low)}")
        right = block(high, 3.4, r"j > 0 \;\; \mathrm{(high)}")
        self.play(FadeIn(left), FadeIn(right))

        # Low band: plain summation
        out_l = bars(np.sum(low, 0), BANDS[0], width=0.13, gap=0.05, scale=0.2).next_to(left, DOWN, buff=0.3)
        low_eq = eq(r"\hat{\Psi}_0 = \sum_{i=1}^{N} \Phi_{i,0}", 22, BANDS[0]).next_to(out_l, DOWN, buff=0.3)
        cap = caption("The low band carries shared structure, so it is simply summed")
        self.play(FadeIn(cap), TransformFromCopy(left[1], out_l), run_time=1.3)
        self.play(FadeIn(low_eq))
        self.wait(1)

        # High bands: sign election, masked sum, then the threshold of Eq. 3
        H = np.array(high)
        S = np.sign(np.sign(H).sum(0))
        agree = np.sign(H) == S
        cap = self.say(cap, "High bands: elect the majority sign, drop the components that disagree", 0.2)
        masked = VGroup(*[bars(h, c, width=0.13, gap=0.05, faded=~a, scale=0.38)
                          for h, c, a in zip(high, TASKS.values(), agree)])
        for m, r in zip(masked, right[1]):
            m.move_to(r)
        self.play(*[Transform(r, m) for r, m in zip(right[1], masked)], run_time=1.3)

        psi = (H * agree).sum(0)
        rho = 0.3
        psi_hat = psi * np.maximum(np.abs(psi) - np.quantile(np.abs(psi), rho), 0)   # Eq. 3 as written
        out_h = bars(psi, BANDS[2], width=0.13, gap=0.05, scale=0.2).next_to(right, DOWN, buff=0.3)
        self.play(TransformFromCopy(right[1], out_h), run_time=1.2)
        eq3 = VGroup(
            eq(r"\Psi_j = \sum_{i=1}^{N} \left(\Phi_{i,j} \odot [\mathrm{sgn}(\Phi_{i,j}) = S_j]\right)", 21),
            eq(r"\hat{\Psi}_j = \Psi_j \odot \mathrm{ReLU}\left(|\Psi_j| - "
               r"\mathrm{quantile}(|\Psi_j|, \rho_j)\right)", 21),
        ).arrange(DOWN, buff=0.2, aligned_edge=LEFT)
        eq3_t = label("(3)", 20, MUTED).next_to(eq3, RIGHT, buff=0.3)
        eq3.set_color(BANDS[2]).next_to(out_h, DOWN, buff=0.3).set_x(3.1)
        eq3_t.next_to(eq3, RIGHT, buff=0.3)
        self.play(FadeIn(eq3[0]))
        self.wait(0.6)
        cap = self.say(cap, "Then soft-threshold, pruning the smallest fraction of what remains", 0.2)
        shrunk = bars(psi_hat / (np.abs(psi_hat).max() + 1e-9) * np.abs(psi).max(), BANDS[2],
                      width=0.13, gap=0.05, scale=0.2)
        shrunk.shift(out_h[0].get_left() - shrunk[0].get_left())
        self.play(Transform(out_h, shrunk), FadeIn(eq3[1]), FadeIn(eq3_t), run_time=1.3)
        self.wait(2)
        self.wipe()

    def reconstruction(self):
        self.heading("Back to weights")
        inv = eq(r"X_{\mathrm{fused}} = \sum_{j=0}^{J-1} g_j(L)\,\Psi_j \approx "
                 r"\sum_{j=0}^{J-1} \left( \sum_{k=0}^{M} c_{j,k}\, T_k(\tilde{L})\, \Psi_j \right)", 28, tag=4)
        res = eq(r"\tau_{\mathrm{final}} = \tau_{\mathrm{synthesized}} \cdot "
                 r"\left( \frac{\sigma(\sum \tau_i)}{\sigma(\tau_{\mathrm{synthesized}})} \right)", 28, tag=5)
        add = eq(r"W_{\mathrm{merged}} = W_{\mathrm{base}} + \alpha\, \tau_{\mathrm{final}}", 32, ACCENT)
        VGroup(inv, res, add).arrange(DOWN, buff=0.55).shift(UP * 0.2)
        cap = caption("The inverse transform brings the merged bands back to a weight update")
        self.play(FadeIn(inv, shift=UP * 0.15), FadeIn(cap))
        self.wait(1.4)
        cap = self.say(cap, "Rescaling to the spread of the plain sum prevents magnitude collapse", 0.2)
        self.play(FadeIn(res, shift=UP * 0.15))
        self.wait(1.4)
        cap = self.say(cap, "One ordinary checkpoint: no training and no cost at inference", 0.2)
        self.play(FadeIn(add, shift=UP * 0.15))
        self.wait(2.2)
        self.wipe()

    def outro(self):
        name = label("Spectral Graph Merging (SGM)", 42)
        line = label("Sum what experts share in the low band; resolve their conflicts in the high bands",
                     24, MUTED)
        res = label("Best average on MergeBench and OptMerge", 24, ACCENT)
        VGroup(name, line, res).arrange(DOWN, buff=0.4)
        self.play(FadeIn(name, shift=UP * 0.2), FadeIn(line), FadeIn(res))
        self.wait(2.5)
