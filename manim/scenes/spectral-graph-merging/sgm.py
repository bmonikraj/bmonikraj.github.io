"""The animation for the blog post content/blog/spectral-graph-merging/.

Paper: "Spectral Graph Merging (SGM): Weight-Space Graph Signal Processing for
Multi-Resolution Model Merging" (ICLR 2027).

One scene follows the blog post and the paper: the intuition (frequency bands, as
in image fusion), why wavelets rather than Fourier or DCT, the problem (task
vectors and destructive interference),
the four steps of SGM (graph representation, spectral decomposition, multi-band
merging, reconstruction), the results and the ablations. The method's notation
follows Algorithm 1 of the paper (Appendix A.9). Matrices and signals are small
toy ones and are labelled as such; the results charts use the paper's numbers.

Equations are typeset with ziamath (pure Python, bundled STIX Two Math font), so
no LaTeX installation is needed.

Render with:  uv run python render.py spectral-graph-merging
"""

import hashlib
from pathlib import Path

import numpy as np
import ziamath as zm
from scipy.fft import dct
from manim import *

# ---------------------------------------------------------------- style
BG = "#0F1426"
INK = "#E8ECF7"
MUTED = "#9AA3BD"
ACCENT = "#8FA4FF"
GRID = "#2A3250"
POS = "#7FB2FF"
NEG = "#FF8A8A"
BASELINE = "#5A6382"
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


def eq(tex, size=30, color=INK, max_width=12.5):
    """A typeset equation."""
    TEX_CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{tex}|{size}|{color}".encode()).hexdigest()[:16]
    path = TEX_CACHE / f"{key}.svg"
    if not path.exists():
        path.write_text(zm.Latex(tex, size=size * 2, color=color).svg())
    m = SVGMobject(str(path), height=None).scale(0.0064)
    if m.width > max_width:
        m.scale_to_fit_width(max_width)
    return m


def hex_rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)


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


def block_matrix(M, d_out, cell=0.36, gap=0.03, vmax=None):
    """A graph matrix over output then input neurons, as a grid of squares. Exact zeros
    are drawn as empty cells, and thin lines mark the output/input blocks."""
    vmax = vmax or np.abs(M).max()
    n = M.shape[0]
    cells = VGroup()
    for r in range(n):
        for c in range(n):
            v = M[r, c]
            sq = Square(cell, stroke_width=0)
            if abs(v) < 1e-9:
                sq.set_fill(GRID, opacity=0.45)
            else:
                sq.set_fill(POS if v > 0 else NEG, opacity=0.18 + 0.82 * min(abs(v) / vmax, 1))
            sq.move_to([c * (cell + gap), -r * (cell + gap), 0])
            cells.add(sq)
    step = cell + gap
    x0, y0 = -cell / 2 - gap, cell / 2 + gap
    split = d_out * step - gap / 2
    span = n * step + gap
    lines = VGroup(Line([x0 + split, y0, 0], [x0 + split, y0 - span, 0]),
                   Line([x0, y0 - split, 0], [x0 + span, y0 - split, 0]))
    lines.set_stroke(MUTED, 1.2, opacity=0.8)
    g = VGroup(cells, lines)
    g.shift(-cells.get_center())
    return g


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


def picture(values, signed=False, height=2.3):
    """A 2D array as an image: grey levels, or blue/red for a signed detail layer."""
    bg, ink, pos, neg = (hex_rgb(c) for c in (BG, INK, POS, NEG))
    if signed:
        v = values / (np.abs(values).max() + 1e-9)
        rgb = bg + np.clip(v, 0, 1)[..., None] * (pos - bg) + np.clip(-v, 0, 1)[..., None] * (neg - bg)
    else:
        v = (values - values.min()) / (np.ptp(values) + 1e-9)
        rgb = bg + v[..., None] * (ink - bg)
    img = ImageMobject(np.clip(rgb, 0, 255).astype(np.uint8))
    img.set_resampling_algorithm(RESAMPLING_ALGORITHMS["nearest"])
    return img.set_height(height)


def gaussian_blur(img, sigma):
    """Low-pass filter by a Gaussian, applied in the Fourier domain."""
    n, m = img.shape
    fy = np.fft.fftfreq(n)[:, None]
    fx = np.fft.fftfreq(m)[None, :]
    H = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(img) * H))


def haar(v):
    """Orthonormal Haar wavelet transform of a signal whose length is a power of two."""
    out, a = [], np.asarray(v, dtype=float)
    while len(a) > 1:
        out.insert(0, (a[0::2] - a[1::2]) / np.sqrt(2))
        a = (a[0::2] + a[1::2]) / np.sqrt(2)
    out.insert(0, a)
    return np.concatenate(out)


def coeffs_for_energy(c, share=0.95):
    """How many of the largest coefficients hold `share` of the energy."""
    e = np.sort(np.asarray(c) ** 2)[::-1]
    return int(np.searchsorted(np.cumsum(e) / e.sum(), share) + 1)


def wave(ys, color, width=4.4, height=0.32):
    """A 1D function on [0, 1] drawn as a curve centred at the origin."""
    xs = np.linspace(-width / 2, width / 2, len(ys))
    return VMobject(stroke_color=color, stroke_width=3).set_points_as_corners(
        [np.array([x, y * height, 0]) for x, y in zip(xs, ys)])


def bipartite_laplacian(tau):
    """Symmetric normalized Laplacian of A = [[0, tau_hat], [tau_hat^T, 0]] (Algorithm 1, steps 5-7)."""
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
    """The paper in one video, about two and a half minutes long."""

    # Video poster: the finished image-fusion grid (A, B and the fused image).
    # Re-check this time if anything before it changes length.
    POSTER_AT = 21.5

    def construct(self):
        self.intro()
        self.intuition()
        self.why_wavelets()
        self.problem()
        self.graph_representation()
        self.spectral_decomposition()
        self.evidence()
        self.multi_band_merging()
        self.reconstruction()
        self.results()
        self.ablations()
        self.outro()

    # ------------------------------------------------------------ helpers
    def wipe(self):
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.6)

    def heading(self, text, step=None):
        t = label(text, 34).to_edge(UP, buff=0.62 if step else 0.45)
        items = [FadeIn(t)]
        if step:
            items.append(FadeIn(label(step.upper(), 15, ACCENT).next_to(t, UP, buff=0.1)))
        self.play(*items, run_time=0.6)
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

    def why_wavelets(self):
        self.heading("Why wavelets, and not Fourier or DCT?")

        # Basis functions: global cosines against local wavelets at several scales
        xs = np.linspace(0, 1, 400)
        cosines = [np.cos(np.pi * k * xs) for k in (1, 3, 8)]
        hat = lambda t: (1 - t ** 2) * np.exp(-t ** 2 / 2)
        wavelets = [hat((xs - c) / w) for c, w in ((0.3, 0.1), (0.66, 0.045), (0.85, 0.02))]
        left = VGroup(*[wave(y, BANDS[0]) for y in cosines]).arrange(DOWN, buff=0.55)
        right = VGroup(*[wave(y, BANDS[2]) for y in wavelets]).arrange(DOWN, buff=0.55)
        left.move_to(LEFT * 3.3 + DOWN * 0.35)
        right.move_to(RIGHT * 3.3 + DOWN * 0.35)
        lt = VGroup(label("Fourier / DCT basis", 22, BANDS[0]), label("global waves", 18, MUTED)).arrange(
            DOWN, buff=0.08).next_to(left, UP, buff=0.4)
        rt = VGroup(label("Wavelet basis", 22, BANDS[2]), label("local waves at several scales", 18, MUTED)).arrange(
            DOWN, buff=0.08).next_to(right, UP, buff=0.4)
        self.play(FadeIn(lt), LaggedStart(*[Create(c) for c in left], lag_ratio=0.2), run_time=1.4)
        cap = self.say(None, "Fourier and DCT waves span the whole signal: they tell which frequencies, not where", 1.2)
        self.play(FadeIn(rt), LaggedStart(*[Create(c) for c in right], lag_ratio=0.2), run_time=1.4)
        cap = self.say(cap, "Wavelets are local and multi-scale: they tell both which frequencies and where", 1.8)
        self.play(FadeOut(VGroup(left, right, lt, rt)), run_time=0.5)

        # A local change: spread over many DCT coefficients, a few wavelet coefficients
        n = 64
        i = np.arange(n)
        v = np.exp(-((i - 44) / 1.0) ** 2) - 0.6 * np.exp(-((i - 46) / 1.0) ** 2)
        c, h = dct(v, norm="ortho"), haar(v)         # both orthonormal: same total energy
        k_c, k_h = coeffs_for_energy(c), coeffs_for_energy(h)
        sc = 0.75 / max(np.abs(c).max(), np.abs(h).max())
        sig = bars(v, INK, width=0.06, gap=0.02, scale=0.75).move_to(UP * 1.75)
        sig_t = label("a local change (64 values)", 20, MUTED).next_to(sig, LEFT, buff=0.4)
        dc = bars(c, BANDS[0], width=0.05, gap=0.016, scale=sc).move_to(LEFT * 3.3 + DOWN * 0.55)
        hw = bars(h, BANDS[2], width=0.05, gap=0.016, scale=sc).move_to(RIGHT * 3.3 + DOWN * 0.55)
        dc_t = label("DCT coefficients", 20, BANDS[0]).next_to(dc, UP, buff=0.5)
        hw_t = label("Haar wavelet coefficients", 20, BANDS[2]).next_to(hw, UP, buff=0.5)
        dc_n = label(f"{k_c} of 64 hold 95% of the energy", 20, BANDS[0]).next_to(dc, DOWN, buff=0.55)
        hw_n = label(f"{k_h} of 64 hold 95% of the energy", 20, BANDS[2]).next_to(hw, DOWN, buff=0.55)
        note = toy_note()
        self.play(FadeIn(note), FadeIn(sig), FadeIn(sig_t))
        self.play(TransformFromCopy(sig, dc), TransformFromCopy(sig, hw), FadeIn(dc_t), FadeIn(hw_t), run_time=1.5)
        self.play(FadeIn(dc_n), FadeIn(hw_n))
        cap = self.say(cap, "A local change spreads over many DCT coefficients, but stays in a few wavelet ones", 2.2)
        cap = self.say(cap, "Task-specific updates are sparse and local, so wavelets can isolate them", 1.8)
        self.play(FadeOut(VGroup(note, sig, sig_t, dc, hw, dc_t, hw_t, dc_n, hw_n)), run_time=0.5)

        # Images live on a pixel grid; weights live on a graph of neurons
        rows = VGroup(
            VGroup(label("images", 26, INK), label("→", 26, MUTED), label("pixel grid", 26, INK),
                   label("→", 26, MUTED), label("wavelets", 26, BANDS[2])),
            VGroup(label("weight matrices", 26, INK), label("→", 26, MUTED), label("neuron graph", 26, ACCENT),
                   label("→", 26, MUTED), label("graph wavelets (SGM)", 26, ACCENT)),
        )
        grid = VGroup(*rows[0], *rows[1]).arrange_in_grid(rows=2, cols=5, buff=(0.35, 0.7),
                                                         col_alignments="rcccl")
        grid.move_to(UP * 0.3)
        self.play(FadeIn(rows[0], shift=UP * 0.15))
        cap = self.say(cap, "Weights have no pixel grid: a basis over weight coordinates depends on neuron order", 1.6)
        self.play(FadeIn(rows[1], shift=UP * 0.15))
        self.say(cap, "Graph wavelets live on the neurons' connections, which reordering does not change", 2.2)
        self.wipe()

    def problem(self):
        rng = np.random.default_rng(3)
        shared = rng.normal(0, 0.6, (5, 5))
        taus = {k: shared + rng.normal(0, 1.1, (5, 5)) for k in TASKS}
        vmax = max(np.abs(t).max() for t in taus.values())

        self.heading("The problem: destructive interference")
        tv = eq(r"\tau_i = W_i - W_{\mathrm{base}}", 30, ACCENT).next_to(UP * 2.6, DOWN, buff=0.2)
        cap = caption("A task vector is what fine-tuning changed in the pretrained weights")
        self.play(FadeIn(tv), FadeIn(cap), FadeIn(toy_note()))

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
        self.wait(0.6)
        cap = self.say(cap, "Merging adds the task vectors into one model, with no extra training", 0.2)
        self.play(FadeIn(ops), TransformFromCopy(VGroup(*[g[0] for g in grids]), hm_m), FadeIn(merged_g[1]))
        self.wait(0.8)

        signs = np.sign(np.stack(list(taus.values())))
        conflict = ~(np.all(signs > 0, 0) | np.all(signs < 0, 0))
        boxes = VGroup(*[SurroundingRectangle(hm_m[r * 5 + c], color=YELLOW, buff=0.02, stroke_width=2.5)
                         for r in range(5) for c in range(5) if conflict[r, c]])
        self.play(Create(boxes))
        cap = self.say(cap, "Where experts disagree in sign, their updates cancel each other out", 1.6)
        self.say(cap, "Which parts of the updates can be shared, and which conflict?", 1.8)
        self.wipe()

    def intuition(self):
        self.heading("The intuition: image fusion")
        # One scene, photographed twice: A is sharp on the left, B on the right.
        n = 96
        y, x = np.mgrid[0:n, 0:n] / n
        smooth = (np.exp(-((x - 0.38) ** 2 + (y - 0.42) ** 2) / 0.05)
                  + 0.6 * np.exp(-((x - 0.72) ** 2 + (y - 0.7) ** 2) / 0.03))
        checker = 0.35 * (((np.floor(x * 16) + np.floor(y * 16)) % 2) * 2 - 1) * ((x > 0.58) & (y < 0.4))
        r = np.hypot(x - 0.25, y - 0.75)
        rings = 0.3 * np.sin(60 * r) * (r < 0.16)
        scene = smooth + checker + rings
        m = 1 / (1 + np.exp(-(x - 0.5) * 40))                  # 0 on the left, 1 on the right
        A = (1 - m) * scene + m * gaussian_blur(scene, 2.5)
        B = m * scene + (1 - m) * gaussian_blur(scene, 2.5)
        lo = {k: gaussian_blur(v, 3.0) for k, v in (("A", A), ("B", B))}
        hi = {"A": A - lo["A"], "B": B - lo["B"]}
        lo_f = (lo["A"] + lo["B"]) / 2                           # average the structure
        hi_f = np.where(np.abs(hi["A"]) >= np.abs(hi["B"]), hi["A"], hi["B"])   # keep the stronger detail
        fused = lo_f + hi_f                                      # ~6x closer to the sharp scene than (A+B)/2

        lo_scale = (min(v.min() for v in (*lo.values(), lo_f)), max(v.max() for v in (*lo.values(), lo_f)))

        def tile(v, kind, h=1.3):
            if kind == "high":
                return picture(v, signed=True, height=h)
            if kind == "low":
                v = np.clip((v - lo_scale[0]) / (lo_scale[1] - lo_scale[0]), 0, 1)
            return picture(v, height=h)

        # The two photos
        bigA, bigB = picture(A, height=2.4), picture(B, height=2.4)
        Group(bigA, bigB).arrange(RIGHT, buff=1.6).shift(DOWN * 0.1)
        tA = label("photo A: left half sharp", 20, MUTED).next_to(bigA, DOWN, buff=0.2)
        tB = label("photo B: right half sharp", 20, MUTED).next_to(bigB, DOWN, buff=0.2)
        self.play(FadeIn(bigA), FadeIn(bigB), FadeIn(tA), FadeIn(tB))
        cap = self.say(None, "Two photos of one scene, each sharp in a different half. How do we combine them?", 1.6)

        # Grid: rows A, B, fused; columns image, low, high
        xs, ys = (-2.6, 0.0, 2.6), (1.5, 0.0, -1.5)
        tiles = {}
        for row, key in enumerate(("A", "B")):
            tiles[key, "img"] = tile(A if key == "A" else B, "img").move_to([xs[0], ys[row], 0])
            tiles[key, "low"] = tile(lo[key], "low").move_to([xs[1], ys[row], 0])
            tiles[key, "high"] = tile(hi[key], "high").move_to([xs[2], ys[row], 0])
        heads = VGroup(label("image", 18, MUTED), label("low frequencies", 18, BANDS[0]),
                       label("high frequencies", 18, BANDS[2]))
        for h, x0 in zip(heads, xs):
            h.move_to([x0, 2.4, 0])
        rows = VGroup(*[label(t, 20, c).move_to([-4.4, y0, 0])
                        for t, c, y0 in (("A", INK, ys[0]), ("B", INK, ys[1]), ("fused", ACCENT, ys[2]))])
        self.play(FadeOut(VGroup(tA, tB)),
                  bigA.animate.set(height=1.3).move_to(tiles["A", "img"]),
                  bigB.animate.set(height=1.3).move_to(tiles["B", "img"]), run_time=1.0)
        self.play(FadeIn(heads), FadeIn(rows[:2]),
                  *[FadeIn(tiles[k, band], shift=RIGHT * 0.4) for k in ("A", "B") for band in ("low", "high")],
                  run_time=1.3)
        cap = self.say(cap, "Split each photo into frequency bands: structure (low) and detail (high)", 1.4)

        # Fuse each band by its own rule
        f_low = tile(lo_f, "low").move_to([xs[1], ys[2], 0])
        f_high = tile(hi_f, "high").move_to([xs[2], ys[2], 0])
        r_low = label("average", 17, BANDS[0]).next_to(f_low, DOWN, buff=0.1)
        r_high = label("keep the stronger detail", 17, BANDS[2]).next_to(f_high, DOWN, buff=0.1)
        cap = self.say(cap, "Fuse each band by its own rule: average the structure, keep the stronger detail", 0.2)
        self.play(FadeIn(rows[2]), FadeIn(f_low, shift=DOWN * 0.4), FadeIn(f_high, shift=DOWN * 0.4), run_time=1.4)
        self.play(FadeIn(r_low), FadeIn(r_high))
        self.wait(1.2)

        # Rebuild
        f_img = tile(fused, "img").move_to([xs[0], ys[2], 0])
        r_img = label("low + high", 17, ACCENT).next_to(f_img, DOWN, buff=0.1)
        cap = self.say(cap, "Rebuilding gives one image that is sharp everywhere, better than either photo", 0.2)
        self.play(FadeIn(f_img, shift=LEFT * 0.4), FadeIn(r_img), run_time=1.4)
        frame = SurroundingRectangle(f_img, color=ACCENT, buff=0.05, stroke_width=2.5)
        self.play(Create(frame))
        self.wait(2)
        self.wipe()

        # The same recipe for models
        self.heading("The same recipe for models")
        pairs = [("photos of one scene", "experts fine-tuned from one base model"),
                 ("frequency bands on the pixel grid", "frequency bands on the neuron graph"),
                 ("average the low band", "aggregate the low band: shared knowledge"),
                 ("keep the stronger detail", "special treatment: resolve conflicts"),
                 ("rebuild the image", "rebuild the merged weights")]
        cells = [label("Image fusion", 22, MUTED), Text(""), label("Model merging (SGM)", 22, ACCENT)]
        for a, b in pairs:
            cells += [label(a, 22, INK), label("→", 22, MUTED), label(b, 22, INK)]
        grid = VGroup(*cells).arrange_in_grid(rows=len(pairs) + 1, cols=3, buff=(0.5, 0.42),
                                              col_alignments="rcl").shift(DOWN * 0.1)
        self.play(FadeIn(VGroup(*cells[:3])))
        self.play(LaggedStart(*[FadeIn(VGroup(*cells[3 + 3 * k: 6 + 3 * k]), shift=RIGHT * 0.15)
                                for k in range(len(pairs))], lag_ratio=0.5), run_time=3.5)
        self.say(None, "SGM follows the same recipe, once a weight matrix has a notion of frequency", 2.4)
        self.wipe()

    def graph_representation(self):
        rng = np.random.default_rng(7)
        d_out, d_in = 4, 3
        tau = rng.normal(0, 1, (d_out, d_in))
        vmax = np.abs(tau).max()

        self.heading("A weight matrix is a bipartite graph", "1 · Graph representation")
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
        self.wait(0.8)

        # Reordering neurons changes the matrix but not the graph
        perm = [2, 0, 1]
        hm_p = heatmap(tau[:, perm], cell=0.6, vmax=vmax).move_to(hm)
        cap = self.say(cap, "Reordering neurons changes the matrix, but not the graph or what the layer computes", 0.2)
        self.play(Transform(hm, hm_p),
                  *[ins[u].animate.move_to(ins[perm.index(u)].get_center()) for u in range(d_in)],
                  *[edges[v * d_in + u].animate.put_start_and_end_on(ins[perm.index(u)].get_center(),
                                                                     outs[v].get_center())
                    for v in range(d_out) for u in range(d_in)], run_time=1.8)
        self.wait(1.2)

        # Lift the same toy τ to a graph signal X, as a matrix: τ and τᵀ fill the
        # output-to-input blocks, and both diagonal blocks are empty (no edges there).
        self.play(FadeOut(VGroup(hm, hm_t, row_t, col_t, ins, outs, edges, in_l, out_l)))
        n = d_out + d_in
        X = np.zeros((n, n))
        X[:d_out, d_out:] = tau
        X[d_out:, :d_out] = tau.T

        src = heatmap(tau, cell=0.42, vmax=vmax).move_to(LEFT * 5.0 + DOWN * 0.15)
        src_t = eq(r"\tau_i", 30, ACCENT).next_to(src, UP, buff=0.3)
        xm = block_matrix(X, d_out, cell=0.4, vmax=vmax).move_to(LEFT * 0.4 + DOWN * 0.15)
        xc = xm[0]
        side = VGroup(label("outputs", 16, MUTED).next_to(VGroup(*xc[:d_out * n]), LEFT, buff=0.2),
                      label("inputs", 16, MUTED).next_to(VGroup(*xc[d_out * n:]), LEFT, buff=0.2))
        top = VGroup(label("outputs", 16, MUTED).next_to(VGroup(*[xc[c] for c in range(d_out)]), UP, buff=0.15),
                     label("inputs", 16, MUTED).next_to(VGroup(*[xc[c] for c in range(d_out, n)]), UP, buff=0.15))
        lift = eq(r"\mathbf{X}_i = \begin{bmatrix} \mathbf{0} & \tau_i \\ \tau_i^{\top} & \mathbf{0} \end{bmatrix}", 30)
        lift.move_to(RIGHT * 4.4 + DOWN * 0.15)
        cap = self.say(cap, "The same τ as a graph signal: one row and one column per neuron", 0.3)
        self.play(FadeIn(src), FadeIn(src_t))
        self.play(FadeIn(xm[1]), *[FadeIn(xc[r * n + c]) for r in range(n) for c in range(n)
                                    if r < d_out and c < d_out or r >= d_out and c >= d_out],
                  FadeIn(side), FadeIn(top), run_time=0.8)
        # τ fills the output-to-input block ...
        self.play(LaggedStart(*[TransformFromCopy(src[r * d_in + c], xc[r * n + d_out + c])
                                for r in range(d_out) for c in range(d_in)], lag_ratio=0.05), run_time=1.4)
        # ... and its transpose the mirror block, so every edge is undirected
        self.play(LaggedStart(*[TransformFromCopy(src[r * d_in + c], xc[(d_out + c) * n + r])
                                for r in range(d_out) for c in range(d_in)], lag_ratio=0.05), run_time=1.4)
        self.play(FadeIn(lift, shift=UP * 0.15))
        cap = self.say(cap, "X is symmetric, and the empty blocks say no output links to an output, no input to an input", 1.6)

        # The shared graph (Eq. 1), built the same way from the normalized mean task vector τ̄
        # (one expert here, so τ̄ is just τ with each row scaled to unit length)
        tau_hat = tau / np.linalg.norm(tau, axis=1, keepdims=True)
        A = np.zeros((n, n))
        A[:d_out, d_out:] = tau_hat
        A[d_out:, :d_out] = tau_hat.T
        L = bipartite_laplacian(tau)
        self.play(FadeOut(VGroup(src, src_t, side, top, lift)),
                  xm.animate.move_to(LEFT * 4.6 + DOWN * 0.35), run_time=0.8)
        x_t = eq(r"\mathbf{X}_i", 28).next_to(xm, UP, buff=0.3)
        am = block_matrix(A, d_out, cell=0.4).move_to(DOWN * 0.35)
        lm = block_matrix(L, d_out, cell=0.4).move_to(RIGHT * 4.6 + DOWN * 0.35)
        adj = eq(r"\mathbf{A} = \begin{bmatrix} \mathbf{0} & \bar{\tau} \\ \bar{\tau}^{\top} & \mathbf{0} \end{bmatrix}", 24, ACCENT)
        lap = eq(r"\mathcal{L} = I - D^{-1/2}\,|\mathbf{A}|\,D^{-1/2}", 24, ACCENT)
        adj.next_to(am, UP, buff=0.3)
        lap.next_to(lm, UP, buff=0.3)
        x_t.align_to(adj, DOWN)
        cap = self.say(cap, "One shared graph for all experts, from the normalized mean task vector τ̄", 0.3)
        self.play(FadeIn(x_t), TransformFromCopy(xm, am), FadeIn(adj, shift=UP * 0.15), run_time=1.2)
        self.wait(0.8)
        self.play(TransformFromCopy(am, lm), FadeIn(lap, shift=UP * 0.15), run_time=1.2)
        cap = self.say(cap, "The Laplacian keeps the same pattern: 1 on the diagonal, and each edge with a minus sign", 2.0)
        self.play(FadeOut(VGroup(xm, x_t, am, adj, lm, lap)), run_time=0.5)
        self.graph_frequency(cap)
        self.wipe()

    def graph_frequency(self, cap):
        """What low and high frequency mean on the shared graph: the Laplacian's own
        lowest and highest eigenvectors, drawn on its neurons."""
        rng = np.random.default_rng(7)
        d_out, d_in = 4, 3
        shared = rng.normal(0, 1, (d_out, d_in))
        mean = np.mean([shared + rng.normal(0, 0.6, (d_out, d_in)) for _ in TASKS], 0)
        L = bipartite_laplacian(mean)
        w, U = np.linalg.eigh(L)
        tau_hat = np.abs(mean / (np.linalg.norm(mean, axis=1, keepdims=True) + 1e-8))

        def drawn(vec, x0):
            vec = vec / np.abs(vec).max()
            vec = vec * np.sign(vec[np.argmax(np.abs(vec))])
            outs = VGroup(*[Dot(radius=0.17) for _ in range(d_out)]).arrange(DOWN, buff=0.45)
            ins = VGroup(*[Dot(radius=0.17) for _ in range(d_in)]).arrange(DOWN, buff=0.75)
            ins.move_to([x0 - 1.0, -0.1, 0])
            outs.move_to([x0 + 1.0, -0.1, 0])
            edges = VGroup(*[Line(ins[u].get_center(), outs[v].get_center(), color=MUTED,
                                  stroke_width=1 + 5 * tau_hat[v, u] / tau_hat.max(), stroke_opacity=0.45)
                             for v in range(d_out) for u in range(d_in)])
            # Node order in L: outputs first, then inputs (A = [[0, tau], [tau^T, 0]])
            for k, dot in enumerate([*outs, *ins]):
                val = vec[k]
                dot.set_fill(interpolate_color(ManimColor(GRID), ManimColor(POS if val >= 0 else NEG),
                                               0.25 + 0.75 * min(abs(val), 1)), 1).set_stroke(INK, 1)
            return VGroup(edges, ins, outs)

        low = drawn(U[:, 0], -3.3)
        high = drawn(U[:, -1], 3.3)
        lt = VGroup(label(f"low frequency (λ = {w[0]:.1f})", 22, BANDS[0]),
                    label("connected neurons move together", 18, MUTED)).arrange(DOWN, buff=0.08)
        ht = VGroup(label(f"high frequency (λ = {w[-1]:.1f})", 22, BANDS[2]),
                    label("connected neurons move in opposite directions", 18, MUTED)).arrange(DOWN, buff=0.08)
        lt.next_to(low, UP, buff=0.35)
        ht.next_to(high, UP, buff=0.35)
        cap = self.say(cap, "Graph frequency: how much a signal changes across connected neurons", 0.2)
        self.play(FadeIn(low), FadeIn(lt), run_time=1.0)
        self.play(FadeIn(high), FadeIn(ht), run_time=1.0)
        self.wait(1.4)
        cap = self.say(cap, "The graph comes from the experts' mean update, so what they share is smooth on it", 2.2)
        self.say(cap, "Where an expert departs from the consensus, its signal changes sharply: high frequency", 2.4)

    def spectral_decomposition(self):
        self.heading("Splitting each update into frequency bands", "2 · Spectral decomposition")

        # Filter bank, formulas from Appendix A.5 (J = 4 bands). Curves are coloured by
        # kernel: after normalization the exp kernel is 1 at λ = 0 but also dominates at
        # high λ, so the paper orders bands by frequency content instead.
        ax = Axes(x_range=[0, 2, 0.5], y_range=[0, 1.1, 0.5], x_length=5.6, y_length=2.2,
                  axis_config={"color": MUTED, "stroke_width": 2}, tips=False).move_to(LEFT * 3.3 + UP * 0.25)
        xl = label("graph frequency: eigenvalue λ of the Laplacian", 20, MUTED).next_to(ax, DOWN, buff=0.12)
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

        cheb = eq(r"\Phi_{i,j} \approx \sum_{k=0}^{M} c_{j,k} T_k(\tilde{\mathcal{L}}) X_i \qquad "
                  r"\tilde{\mathcal{L}} = \frac{2}{\lambda_{\max}} \mathcal{L} - I \qquad "
                  r"J = \lfloor \log_2(\chi + 1) \rfloor", 28, ACCENT, max_width=12)
        cheb.next_to(cap, UP, buff=0.4)
        cap = self.say(cap, "Chebyshev polynomials avoid an eigendecomposition; the band count J adapts per layer", 0.2)
        self.play(FadeIn(cheb, shift=UP * 0.15))
        self.wait(1.4)

        # Decompose three toy experts on a toy bipartite graph (exact here; SGM uses
        # the Chebyshev approximation)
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
        self.say(cap, "Three experts on the same graph, overlaid band by band, from low to high frequency", 2.0)
        self.wipe()

    def evidence(self):
        """Where experts disagree, band by band: the idea behind Fig. 2 and Fig. 9 of the
        paper, on hand-made toy numbers for the three toy experts."""
        self.heading("Where do experts disagree?", "2 · Spectral decomposition")
        self.play(FadeIn(toy_note()), run_time=0.3)

        # ---- Energy per band, relative to the band's mean (each band's mean is 100)
        experts = {name: (col, v) for (name, col), v in zip(TASKS.items(), (
            [100.0, 99.0, 92.0, 65.0], [100.0, 101.0, 106.0, 128.0], [100.0, 100.0, 102.0, 107.0]))}
        vals = np.array([v for _, v in experts.values()])
        mu, sd = vals.mean(0), vals.std(0)
        ax = Axes(x_range=[-0.4, 3.4, 1], y_range=[55, 145, 15], x_length=7.4, y_length=4.0,
                  axis_config={"color": MUTED, "stroke_width": 2, "include_tip": False},
                  ).move_to(LEFT * 1.4 + DOWN * 0.25)
        yn = VGroup(*[label(str(v), 16, MUTED).next_to(ax.c2p(-0.4, v), LEFT, buff=0.12) for v in (70, 100, 130)])
        low_zone = Polygon(ax.c2p(-0.4, 55), ax.c2p(0.5, 55), ax.c2p(0.5, 145), ax.c2p(-0.4, 145),
                           stroke_width=0).set_fill(BANDS[0], 0.10)
        high_zone = Polygon(ax.c2p(0.5, 55), ax.c2p(3.4, 55), ax.c2p(3.4, 145), ax.c2p(0.5, 145),
                            stroke_width=0).set_fill(BANDS[2], 0.07)
        xl = VGroup(*[label(f"band {j}", 18, MUTED).next_to(ax.c2p(j, 55), DOWN, buff=0.15) for j in range(4)])
        yl = label("energy, % of band mean", 18, MUTED).rotate(PI / 2).next_to(ax, LEFT, buff=0.6)
        base = DashedLine(ax.c2p(-0.4, 100), ax.c2p(3.4, 100), color=INK, stroke_width=2)
        spread = Polygon(*[ax.c2p(j, mu[j] + sd[j]) for j in range(4)],
                         *[ax.c2p(j, mu[j] - sd[j]) for j in reversed(range(4))],
                         stroke_width=0).set_fill(MUTED, 0.22)
        lines = VGroup()
        for name, (col, v) in experts.items():
            pts = [ax.c2p(j, v[j]) for j in range(4)]
            lines.add(VGroup(VMobject(stroke_color=col, stroke_width=3).set_points_as_corners(pts),
                             *[Dot(p_, radius=0.06, color=col) for p_ in pts]))
        legend = VGroup(*[VGroup(Dot(radius=0.07, color=c), label(n, 18, c)).arrange(RIGHT, buff=0.15)
                          for n, (c, _) in experts.items()],
                        VGroup(Square(0.18, stroke_width=0).set_fill(MUTED, 0.4), label("±1 std across experts", 18, MUTED)).arrange(RIGHT, buff=0.15),
                        ).arrange(DOWN, aligned_edge=LEFT, buff=0.16).next_to(ax, RIGHT, buff=0.5)
        cap = caption("Each expert's energy in each band, relative to the band's mean, for one weight matrix")
        self.play(Create(ax), FadeIn(low_zone), FadeIn(high_zone), FadeIn(xl), FadeIn(yl), FadeIn(yn), FadeIn(cap), run_time=1.0)
        self.play(Create(base), FadeIn(legend), LaggedStart(*[Create(l) for l in lines], lag_ratio=0.15), run_time=2.0)
        self.play(FadeIn(spread))
        cap = self.say(cap, "Band 0: the experts agree. In the higher bands they drift apart", 3.0)
        self.play(FadeOut(VGroup(ax, low_zone, high_zone, xl, yl, yn, base, spread, lines, legend)), run_time=0.5)

        # ---- Disagreement (variance across experts) per band, for every weight matrix
        rng = np.random.default_rng(11)
        n_bands, n_cols = 4, 12
        V = np.vstack([rng.uniform(0.02, 0.10, n_cols),
                       rng.uniform(0.45, 1.00, n_cols),
                       rng.uniform(0.35, 0.90, n_cols),
                       rng.uniform(0.25, 0.75, n_cols)])
        cw, rh, x0, y0 = 0.72, 0.62, -4.6, 1.6
        stops = [ManimColor(GRID), ManimColor("#F6AD55"), ManimColor("#F56565")]

        def colour(v):
            t = min(v, 1.0)
            return interpolate_color(stops[0], stops[1], t / 0.5) if t < 0.5 else interpolate_color(stops[1], stops[2], (t - 0.5) / 0.5)

        cells = VGroup(*[Rectangle(width=cw - 0.05, height=rh - 0.05, stroke_width=0).set_fill(colour(V[r, c]), 1)
                         .move_to([x0 + (c + 0.5) * cw, y0 - (r + 0.5) * rh, 0])
                         for r in range(n_bands) for c in range(n_cols)])
        rows = VGroup(*[label(f"band {r}", 18, MUTED).next_to([x0, y0 - (r + 0.5) * rh, 0], LEFT, buff=0.2)
                        for r in range(n_bands)])
        cols_t = label("weight matrices, from the first layer to the last", 18, MUTED).next_to(cells, DOWN, buff=0.25)
        bar = VGroup(*[Rectangle(width=0.3, height=0.06, stroke_width=0).set_fill(colour(k / 40), 1)
                       for k in range(41)]).arrange(UP, buff=0).next_to(cells, RIGHT, buff=0.4)
        bar_t = VGroup(label("high", 15, MUTED).next_to(bar, UP, buff=0.08), label("low", 15, MUTED).next_to(bar, DOWN, buff=0.08))
        cap = self.say(cap, "How much the experts disagree in each band, for every weight matrix", 0.2)
        self.play(FadeIn(rows), FadeIn(cols_t), FadeIn(bar), FadeIn(bar_t),
                  LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.02), run_time=2.0)
        self.wait(1.2)
        calm = SurroundingRectangle(VGroup(*cells[:n_cols]), color=BANDS[0], buff=0.06, stroke_width=2.5)
        hot = SurroundingRectangle(VGroup(*cells[n_cols:]), color=BANDS[3], buff=0.06, stroke_width=2.5)
        self.play(Create(calm))
        cap = self.say(cap, "Band 0 stays calm: the experts share it", 1.6)
        self.play(Create(hot))
        cap = self.say(cap, "The higher bands carry the disagreement, in every matrix", 2.0)
        self.say(cap, "So: aggregate the low band, and give the higher bands special treatment", 2.2)
        self.wipe()

    def multi_band_merging(self):
        self.heading("Merging band by band", "3 · Multi-band merging")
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

        # Approximation band: dense summation (Algorithm 1, step 18)
        out_l = bars(np.sum(low, 0), BANDS[0], width=0.13, gap=0.05, scale=0.2).next_to(left, DOWN, buff=0.3)
        low_eq = eq(r"\hat{\Psi}_0 = \sum_{i=1}^{N} \Phi_{i,0}", 22, BANDS[0]).next_to(out_l, DOWN, buff=0.3)
        cap = caption("The low band carries shared knowledge, so it is aggregated by a plain sum")
        self.play(FadeIn(cap), TransformFromCopy(left[1], out_l), run_time=1.3)
        self.play(FadeIn(low_eq))
        self.wait(1)

        # Detail bands: sign consensus, masked sum, soft threshold (steps 20-23)
        H = np.array(high)
        S = np.sign(np.sign(H).sum(0))
        agree = np.sign(H) == S
        cap = self.say(cap, "High bands: elect the majority sign, drop the components that disagree", 0.2)
        masked = VGroup(*[bars(h, c, width=0.13, gap=0.05, faded=~a, scale=0.38)
                          for h, c, a in zip(high, TASKS.values(), agree)])
        for m, r in zip(masked, right[1]):
            m.move_to(r)
        self.play(*[Transform(r, m) for r, m in zip(right[1], masked)], run_time=1.3)

        psi_hat = (H * agree).sum(0)
        rho = 0.3
        psi = np.sign(psi_hat) * np.maximum(np.abs(psi_hat) - np.quantile(np.abs(psi_hat), rho), 0)
        out_h = bars(psi_hat, BANDS[2], width=0.13, gap=0.05, scale=0.2).next_to(right, DOWN, buff=0.3)
        self.play(TransformFromCopy(right[1], out_h), run_time=1.2)
        alg = VGroup(
            eq(r"\Psi_j = \sum_{i=1}^{N} (\Phi_{i,j} \odot [\mathrm{sgn}(\Phi_{i,j}) = \mathcal{S}_j])", 21),
            eq(r"\hat{\Psi}_j = \Psi_j \odot \mathrm{ReLU}(|\Psi_j| - "
               r"\mathrm{quantile}(|\Psi_j|, \rho_j))", 21),
        ).arrange(DOWN, buff=0.2, aligned_edge=LEFT).set_color(BANDS[2])
        alg.next_to(out_h, DOWN, buff=0.3).set_x(3.0)
        self.play(FadeIn(alg[0]))
        self.wait(0.6)
        cap = self.say(cap, "Then soft-threshold: shrink everything, pruning the smallest fraction ρ of the band", 0.2)
        shrunk = bars(psi, BANDS[2], width=0.13, gap=0.05, scale=0.2)
        shrunk.shift(out_h[0].get_left() - shrunk[0].get_left())
        self.play(Transform(out_h, shrunk), FadeIn(alg[1]), run_time=1.3)
        self.wait(1.2)
        self.say(cap, "Higher bands are pruned less: ρ starts at ζ = 0.1 and shrinks by γ = 0.8 per band", 2)
        self.wipe()

    def reconstruction(self):
        self.heading("Back to weights", "4 · Reconstruction")
        inv = eq(r"\mathbf{X}_{fused} = \sum_{j=0}^{J-1} g_j(\mathcal{L}) \Psi_j \approx \sum_{j=0}^{J-1} \left( \sum_{k=0}^{M} c_{j,k} T_k(\tilde{\mathcal{L}}) \Psi_j \right)", 28)
        res = eq(r"\tau_{final} = \tau_{synthesized} \cdot "
                 r"\left( \frac{\sigma(\sum \tau_i)}{\sigma(\tau_{synthesized})} \right)", 28)
        add = eq(r"W_{\mathrm{merged}} = W_{\mathrm{base}} + \alpha \tau_{final}", 32, ACCENT)
        VGroup(inv, res, add).arrange(DOWN, buff=0.55).shift(UP * 0.2)
        cap = caption("The inverse transform brings the merged bands back to a task vector")
        self.play(FadeIn(inv, shift=UP * 0.15), FadeIn(cap))
        self.wait(1.4)
        cap = self.say(cap, "Energy rescaling keeps the magnitude of the updates from collapsing", 0.2)
        self.play(FadeIn(res, shift=UP * 0.15))
        self.wait(1.4)
        cap = self.say(cap, "One ordinary checkpoint: no training and no extra cost at inference", 0.2)
        self.play(FadeIn(add, shift=UP * 0.15))
        self.wait(2.2)
        self.wipe()

    def results(self):
        self.heading("Results: average accuracy (%)")
        data = [("Gemma-2-2B", 38.10, 41.30), ("Gemma-2-2B-IT", 52.70, 54.80),
                ("Llama-3.2-3B", 38.70, 42.50), ("Llama-3.2-3B-Inst.", 61.70, 65.20),
                ("Qwen2-VL-7B", 63.30, 63.72)]
        y0, unit, w = -1.75, 3.3 / 70, 0.5
        floor = Line(LEFT * 6.3, RIGHT * 6.3, color=GRID, stroke_width=2).set_y(y0)
        groups = VGroup()
        for k, (name, base, sgm) in enumerate(data):
            x = -5.0 + k * 2.5
            b = Rectangle(width=w, height=base * unit, stroke_width=0).set_fill(BASELINE, 1)
            s = Rectangle(width=w, height=sgm * unit, stroke_width=0).set_fill(ACCENT, 1)
            b.move_to([x - w / 2 - 0.04, y0 + b.height / 2, 0])
            s.move_to([x + w / 2 + 0.04, y0 + s.height / 2, 0])
            vb = label(f"{base:.1f}", 16, MUTED).next_to(b, UP, buff=0.08)
            vs = label(f"{sgm:.2f}" if k == 4 else f"{sgm:.1f}", 16, ACCENT).next_to(s, UP, buff=0.08)
            nm = label(name, 17, INK).next_to([x, y0, 0], DOWN, buff=0.18)
            groups.add(VGroup(b, s, vb, vs, nm))
        bench = VGroup(label("MergeBench", 18, MUTED).move_to([-1.25, y0 - 0.75, 0]),
                       label("OptMerge", 18, MUTED).move_to([5.0, y0 - 0.75, 0]))
        legend = VGroup(
            VGroup(Square(0.22, stroke_width=0).set_fill(BASELINE, 1),
                   label("best baseline", 18, MUTED)).arrange(RIGHT, buff=0.15),
            VGroup(Square(0.22, stroke_width=0).set_fill(ACCENT, 1),
                   label("SGM", 18, ACCENT)).arrange(RIGHT, buff=0.15),
        ).arrange(RIGHT, buff=0.5).next_to(UP * 2.75, DOWN, buff=0.2)
        self.play(Create(floor), FadeIn(legend), FadeIn(bench))
        self.play(LaggedStart(*[GrowFromEdge(VGroup(g[0], g[1]), DOWN) for g in groups], lag_ratio=0.15),
                  LaggedStart(*[FadeIn(g[4]) for g in groups], lag_ratio=0.15), run_time=2)
        self.play(LaggedStart(*[FadeIn(VGroup(g[2], g[3])) for g in groups], lag_ratio=0.1))
        self.say(None, "Best average on every model, with the largest gains on language models: +2.1 to +3.8", 3.0)
        self.wipe()

    def ablations(self):
        self.heading("What makes SGM work")
        sub = label("Ablations on Llama-3.2-3B-Instruct: change from full SGM (65.20)", 20, MUTED)
        sub.next_to(UP * 2.75, DOWN, buff=0.2)
        rows = [("Identity graph", -3.67, ACCENT), ("Random graph", -3.42, ACCENT),
                ("Base-model graph", -3.12, ACCENT), ("Low frequencies only", -2.23, BANDS[1]),
                ("Highest frequencies only", -4.36, BANDS[1]), ("DARE", -2.49, BANDS[2]),
                ("Element-wise maximum", -1.99, BANDS[2]), ("Element-wise mean", -2.20, BANDS[2]),
                ("No energy rescaling", -1.66, MUTED)]
        # Bars hang to the left of zero (full SGM): the further left, the more SGM loses
        # without that component, so the more important the component is.
        x0, unit = 1.0, 1.15
        top, step = 1.75, 0.42
        bottom = top - 8 * step
        chart = VGroup()
        for k, (name, d, col) in enumerate(rows):
            y = top - k * step
            bar = Rectangle(width=abs(d) * unit, height=0.28, stroke_width=0).set_fill(col, 0.9)
            bar.move_to([x0 - bar.width / 2, y, 0])
            nm = label(name, 18, INK).next_to([x0, y, 0], RIGHT, buff=0.25)
            val = label(f"−{abs(d):.2f}", 17, col).next_to(bar, LEFT, buff=0.12)
            chart.add(VGroup(bar, nm, val))
        groups = VGroup(label("graph", 17, ACCENT), label("bands", 17, BANDS[1]),
                        label("fusion rule", 17, BANDS[2]), label("rescaling", 17, MUTED))
        for g, (a, b) in zip(groups, [(0, 2), (3, 4), (5, 7), (8, 8)]):
            g.move_to([6.1, (chart[a][0].get_y() + chart[b][0].get_y()) / 2, 0])
        axis = Line([x0, top + 0.22, 0], [x0, bottom - 0.25, 0], color=INK, stroke_width=2)
        y_ax = bottom - 0.4
        scale = VGroup(Line([x0 - 4.6 * unit, y_ax, 0], [x0, y_ax, 0], color=GRID, stroke_width=2),
                       *[VGroup(Line([x0 - v * unit, y_ax - 0.06, 0], [x0 - v * unit, y_ax + 0.06, 0],
                                     color=MUTED, stroke_width=2),
                                label(f"−{v}" if v else "0", 15, MUTED).move_to([x0 - v * unit, y_ax - 0.22, 0]))
                         for v in range(5)])
        grid = VGroup(*[DashedLine([x0 - v * unit, top + 0.2, 0], [x0 - v * unit, y_ax, 0],
                                   color=GRID, stroke_width=1, dash_length=0.06) for v in range(1, 5)])
        more = VGroup(Arrow(RIGHT * 1.2, ORIGIN, buff=0, color=MUTED, stroke_width=3,
                            max_tip_length_to_length_ratio=0.2),
                      label("further left: a bigger drop without it, so a more important part", 16, MUTED)
                      ).arrange(RIGHT, buff=0.2)
        more.move_to([x0 - 4.6 * unit / 2, y_ax - 0.55, 0])
        self.play(FadeIn(sub), Create(axis), FadeIn(scale), FadeIn(grid))
        self.play(LaggedStart(*[AnimationGroup(GrowFromEdge(r[0], RIGHT), FadeIn(r[1]), FadeIn(r[2]))
                                for r in chart], lag_ratio=0.12), FadeIn(groups), run_time=2.4)
        self.play(FadeIn(more))
        self.say(None, "Every part counts: the task-derived graph, multiple bands, the fusion rule, rescaling", 3)
        self.wipe()

    def outro(self):
        name = label("Spectral Graph Merging (SGM)", 42)
        line = label("Treat weight updates as graph signals, and merge each frequency band its own way",
                     24, MUTED)
        res = label("Best average on MergeBench and OptMerge", 24, ACCENT)
        VGroup(name, line, res).arrange(DOWN, buff=0.4)
        self.play(FadeIn(name, shift=UP * 0.2), FadeIn(line), FadeIn(res))
        self.wait(2.5)
