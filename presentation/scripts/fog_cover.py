# /// script
# dependencies = ["numpy", "pillow", "scipy"]
# ///
"""Fog over the last (full-render) hand of the cover, as a seamless looping video (MP4, or GIF by extension).

Cuts the fourth slot out of figures/lineage/lineage_cover.png and shrouds it: thick fog
that churns in place, the hand blurred more where the fog is thick, and a few sparkles
that twinkle around it. The fog is a noise field that is periodic in time (filtered white
noise on a 3D grid, x/y/t, wrapped by the FFT) and each sparkle twinkles a whole number
of times per loop, so the last frame runs straight into the first one. The result is put on the
slide's black background (neither format has soft alpha here).

    uv run scripts/fog_cover.py figures/lineage/lineage_cover_fog.mp4
"""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent


def periodic_noise(shape, beta, seed, t_stretch=1):
    """Noise with a 1/k^beta spectrum, periodic along every axis; axis 0 (time) changes t_stretch times slower."""
    rng = np.random.default_rng(seed)
    spec = np.fft.fftn(rng.standard_normal(shape))
    g = list(np.meshgrid(*[np.fft.fftfreq(n) * n for n in shape], indexing="ij"))
    g[0] = g[0] * t_stretch
    k = np.sqrt(sum(x**2 for x in g))
    k[(0,) * len(shape)] = 1
    spec *= k**-beta
    spec[(0,) * len(shape)] = 0
    f = np.real(np.fft.ifftn(spec))
    return (f - f.mean()) / f.std()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", type=Path)
    p.add_argument("--cover", type=Path, default=HERE.parent / "figures/lineage/lineage_cover.png")
    p.add_argument("--slot", type=int, default=3, help="which of the four slots (0-3)")
    p.add_argument("--width", type=int, default=600, help="output width in px")
    p.add_argument("--frames", type=int, default=96)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--density", type=float, default=3.2, help="fog opacity scale (capped at 0.95)")
    p.add_argument("--blur", type=float, default=0.0, help="blur of the hand in clear air, px (x4 in thick fog); 0 = sharp")
    p.add_argument("--sparkles", type=int, default=45)
    p.add_argument("--sparkle", type=float, default=1.3, help="sparkle brightness")
    p.add_argument("--seed", type=int, default=3)
    a = p.parse_args()

    cover = Image.open(a.cover).convert("RGBA")
    sw = cover.width // 4
    tile = cover.crop((a.slot * sw, 0, (a.slot + 1) * sw, cover.height))
    W = a.width
    H = round(tile.height * W / tile.width)
    tile = np.asarray(tile.resize((W, H), Image.LANCZOS), dtype=np.float32) / 255
    rgb, alpha = tile[..., :3], tile[..., 3:]

    # Where the fog sits: a wide cloud around the hand, heavier low down, fading out softly
    # (flat over most of the slot, then a soft oval fade so the slot's edges never show).
    halo = gaussian_filter(alpha[..., 0], sigma=W * 0.16)
    halo /= halo.max()
    yy, xx = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
    rad = np.hypot((xx - 0.5) / 0.5, (yy - 0.5) / 0.5)
    # The edge is a soft super-Gaussian in rad, roughened per frame by the fog noise (below), so it is no clean circle.
    oval = np.exp(-((rad / 0.9) ** 4))
    low = 0.75 + 0.25 * yy
    edge = np.clip(np.minimum.reduce([xx, 1 - xx, yy, 1 - yy]) / 0.2, 0, 1) ** 1.5  # zero at the slot edge, always
    inner = np.clip(0.85 + 0.3 * halo, 0, 1) * low * edge

    # Fog that churns in place (no drift): two noise layers, periodic in t and stretched in t so it moves slowly.
    s = 4  # noise grid is 1/s of the output
    gh, gw = H // s, W // s
    T = a.frames
    big = periodic_noise((T, gh, gw), beta=2.8, seed=a.seed, t_stretch=4)
    small = periodic_noise((T, gh, gw), beta=2.2, seed=a.seed + 1, t_stretch=3)

    # The hand, premultiplied, sharp-ish and very blurred; thick fog shows the blurred one.
    hand = 0.65 * rgb * alpha  # a little dimmed
    soft = np.stack([gaussian_filter(hand[..., c], a.blur) for c in range(3)], -1)
    blurry = np.stack([gaussian_filter(hand[..., c], a.blur * 4) for c in range(3)], -1)

    # Sparkles: points near the hand that twinkle a whole number of times per loop.
    rng = np.random.default_rng(a.seed + 2)
    weight = (np.sqrt(halo) * oval).ravel()
    idx = rng.choice(H * W, size=a.sparkles, replace=False, p=weight / weight.sum())
    sy, sx = np.divmod(idx, W)
    cycles = rng.integers(1, 4, a.sparkles)
    phase = rng.random(a.sparkles)
    size = rng.uniform(1.2, 2.6, a.sparkles)
    r = 26
    ky, kx = np.mgrid[-r : r + 1, -r : r + 1].astype(np.float32)
    def star(sc):
        core = np.exp(-(kx**2 + ky**2) / (2 * (1.0 * sc) ** 2))
        glow = 0.25 * np.exp(-(kx**2 + ky**2) / (2 * (4.0 * sc) ** 2))
        rays = np.exp(-(ky**2) / (0.5 * sc) - np.abs(kx) / (5 * sc)) + np.exp(-(kx**2) / (0.5 * sc) - np.abs(ky) / (5 * sc))
        return core + glow + 0.6 * rays
    stamps = [star(sc) for sc in size]
    spark_col = np.array([1.0, 0.97, 0.9], dtype=np.float32)
    fog_col = np.array([0.72, 0.76, 0.84], dtype=np.float32)

    tmp = Path(tempfile.mkdtemp())
    try:
        for t in range(T):
            n = 0.65 * big[t] + 0.35 * small[t]
            n = np.asarray(Image.fromarray(n.astype(np.float32)).resize((W, H), Image.BICUBIC))
            fog = np.clip((n + 1.2) / 2.4, 0, 1) ** 1.2
            envelope = inner * np.exp(-((rad * (1 - 0.12 * np.clip(n, -2, 2))) / 0.9) ** 4)
            d = np.clip(a.density * fog * envelope, 0, 0.95)[..., None]
            m = np.clip(0.3 + 1.2 * fog * envelope, 0, 1)[..., None]
            h = soft * (1 - m) + blurry * m
            # Thin fog is dim and hides more than it lights; only the dense wisps glow.
            out = h * (1 - d) + fog_col * d * (0.35 + 0.65 * fog[..., None])

            sp = np.zeros((H, W), np.float32)
            b = np.maximum(0, np.sin(2 * np.pi * (cycles * t / T + phase))) ** 6
            for i in np.nonzero(b > 0.01)[0]:
                y0, x0 = sy[i] - r, sx[i] - r
                ys, xs = slice(max(y0, 0), min(y0 + 2 * r + 1, H)), slice(max(x0, 0), min(x0 + 2 * r + 1, W))
                st = stamps[i][ys.start - y0 : ys.stop - y0, xs.start - x0 : xs.stop - x0]
                sp[ys, xs] += b[i] * st
            out = out + a.sparkle * (sp * edge)[..., None] * spark_col
            Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(tmp / f"f{t:04d}.png")

        a.out.parent.mkdir(parents=True, exist_ok=True)
        if a.out.suffix == ".gif":
            enc = ["-filter_complex",
                   "[0]split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=sierra2_4a",
                   "-loop", "0"]
        else:  # .mp4, what the slide uses: about 15x smaller than the GIF, keeps the fog grain, no dithering
            enc = ["-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", str(tmp / "f%04d.png"),
                        *enc, str(a.out)], check=True)
        Image.open(tmp / "f0000.png").convert("RGB").save(a.out.with_name(a.out.stem + "_poster.jpg"), quality=88)
    finally:
        shutil.rmtree(tmp)
    print(a.out, f"{a.out.stat().st_size / 1e6:.1f} MB", f"{W}x{H}", f"{T} frames @ {a.fps} fps")


if __name__ == "__main__":
    main()
