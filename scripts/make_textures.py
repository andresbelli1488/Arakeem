"""Synthesises the project's tiling surface textures from noise. Needs numpy and Pillow; results are committed, so this rarely runs.

  python scripts/make_textures.py

T_Grain  R broad mottling, G fine grit, B vertical weather streaks     T_GrainN  plaster relief
T_Sand   R ripple height, G grit                                       T_SandN   wind ripples
T_Pave   R stone tone, G joint mask                                    T_PaveN   irregular flagstones
"""
import os

import numpy as np
from PIL import Image

N = 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SourceArt")
rng = np.random.default_rng(7207)
fy, fx = np.meshgrid(np.fft.fftfreq(N) * N, np.fft.fftfreq(N) * N, indexing="ij")


def spectral(power, lo=1.0, hi=N, sx=1.0, sy=1.0):
    """Tiling noise with a power-law spectrum, scaled to 0..1. sx and sy stretch it along an axis."""
    f = np.hypot(fx * sx, fy * sy)
    amp = np.where((f >= lo) & (f <= hi), 1.0 / np.maximum(f, 1.0) ** power, 0.0)
    img = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amp).real
    a, b = np.percentile(img, [0.5, 99.5])
    return np.clip((img - a) / (b - a), 0, 1)


def normal(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, -dy, np.ones_like(height)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5


def save(name, *channels):
    img = channels[0] if len(channels) == 1 else np.dstack(channels)
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))


def flagstones(cells=9):
    """Tiling Voronoi cells on a jittered grid: distance to the nearest joint, and a tone per stone."""
    y, x = np.mgrid[0:N, 0:N] / N * cells
    x = x + 0.25 * (spectral(1.8, 1, 24) - 0.5)
    y = y + 0.25 * (spectral(1.8, 1, 24) - 0.5)
    jitter, tone = rng.uniform(0.18, 0.82, (cells, cells, 2)), rng.uniform(0, 1, (cells, cells))
    d1, d2, t = np.full((N, N), 9.0), np.full((N, N), 9.0), np.zeros((N, N))
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    for oy in range(-2, 3):
        for ox in range(-2, 3):
            cx, cy = (ix + ox) % cells, (iy + oy) % cells
            d = np.hypot(ix + ox + jitter[cy, cx, 0] - x, iy + oy + jitter[cy, cx, 1] - y)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            t, d1 = np.where(near, tone[cy, cx], t), np.where(near, d, d1)
    return np.clip((d2 - d1) / 0.13, 0, 1), t


def main():
    os.makedirs(OUT, exist_ok=True)
    broad, grit = spectral(1.7, 1, 90), spectral(0.55, 40, 500)
    streaks = spectral(1.5, 2, 300, sx=1.0, sy=9.0)
    save("T_Grain", broad, grit, streaks)
    save("T_GrainN", normal(0.75 * spectral(1.6, 3, 220) + 0.09 * grit, 9.0))

    v, u = np.mgrid[0:N, 0:N] / N * 2 * np.pi
    bend = 2.6 * (spectral(2.2, 1, 9) - 0.5) * 2
    phase = 15 * u + bend * 2.2 + 2 * np.sin(v)
    ripple = (0.5 + 0.5 * np.sin(phase + 0.5 * np.sin(phase))) * (0.55 + 0.45 * spectral(2.0, 1, 7))
    save("T_Sand", ripple, grit, broad)
    save("T_SandN", normal(ripple + 0.05 * grit, 7.0))

    joint, tone = flagstones()
    face = joint ** 0.6
    save("T_Pave", 0.6 * tone + 0.4 * broad, joint, grit)
    save("T_PaveN", normal(face + 0.18 * spectral(1.4, 6, 260) + 0.04 * grit, 5.0))


if __name__ == "__main__":
    main()
