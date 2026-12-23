"""Physically modelled star images for the OpenCollimator website.

Scalar Fourier-optics model (Fraunhofer diffraction, see Goodman,
"Introduction to Fourier Optics", ch. 4 and 6):

  PSF(x, y; lambda) = |FFT{ P(u, v) * exp(i 2 pi W(u, v) / lambda) }|^2

* P: annular pupil of an 8-inch (203 mm) f/6 Newtonian with a 25 % linear
  central obstruction and a 4-vane spider (vane width 1 mm).
* W: wavefront error built from Zernike terms (Noll normalisation):
  defocus Z4 and coma Z7/Z8. On-axis coma is the signature of a tilted
  mirror, i.e. miscollimation (Suiter, "Star Testing Astronomical
  Telescopes", ch. 9).
* Polychromatic: 7 wavelengths from 450 to 650 nm, weighted by a rough
  sensor response.
* Atmospheric seeing: Kolmogorov phase screens (FFT method, r0 given at
  550 nm, scaling lambda^(6/5)), averaged over many short exposures,
  which is what a live stack shows.
* Detector: shot noise plus Gaussian read noise, then an asinh stretch as
  a capture program would display it.

Requires numpy and pillow. Usage: python3 simulate_star_images.py OUTDIR
"""
import sys

import numpy as np
from PIL import Image

RNG = np.random.default_rng(42)

D_MM = 203.0             # aperture
OBSTRUCTION = 0.25       # linear central obstruction ratio
VANE_MM = 1.0            # spider vane width
WAVELENGTHS_NM = np.linspace(450, 650, 7)
WEIGHTS = np.exp(-((WAVELENGTHS_NM - 540) / 90) ** 2)
NPUP = 256               # samples across the pupil diameter


def pupil_grid(npup):
    c = (np.arange(npup) - npup / 2 + 0.5) / (npup / 2)
    u, v = np.meshgrid(c, c)
    rho = np.hypot(u, v)
    theta = np.arctan2(v, u)
    vane = VANE_MM / (D_MM / 2)
    p = (rho <= 1) & (rho >= OBSTRUCTION)
    p &= ~((np.abs(u) < vane / 2) | (np.abs(v) < vane / 2))
    return u, v, rho, theta, p.astype(float)


def zernike_wavefront(rho, theta, defocus=0.0, coma_x=0.0, coma_y=0.0):
    """Wavefront in waves at 550 nm, Noll-normalised RMS coefficients."""
    z4 = np.sqrt(3) * (2 * rho**2 - 1)
    z7 = np.sqrt(8) * (3 * rho**3 - 2 * rho) * np.sin(theta)
    z8 = np.sqrt(8) * (3 * rho**3 - 2 * rho) * np.cos(theta)
    return defocus * z4 + coma_y * z7 + coma_x * z8


def kolmogorov_screen(n, pixel_m, r0_m):
    """Phase screen in radians at 550 nm (Lane et al. 1992 FFT method)."""
    fx = np.fft.fftfreq(n, pixel_m)
    fx, fy = np.meshgrid(fx, fx)
    f = np.hypot(fx, fy)
    f[0, 0] = 1.0
    psd = 0.023 * r0_m ** (-5 / 3) * f ** (-11 / 3)
    psd[0, 0] = 0.0
    df = 1.0 / (n * pixel_m)
    c = (RNG.normal(size=(n, n)) + 1j * RNG.normal(size=(n, n))) * np.sqrt(psd) * df
    return np.real(np.fft.ifft2(c)) * n * n


def remove_tilt(phase, u, v, p):
    m = p > 0
    a = np.c_[np.ones(m.sum()), u[m], v[m]]
    coef, *_ = np.linalg.lstsq(a, phase[m], rcond=None)
    return phase - (coef[0] + coef[1] * u + coef[2] * v)


def psf(wavefront_waves_550, nfft, frames=1, r0_mm=None, keep_tilt=False):
    u, v, rho, theta, p = pupil_grid(NPUP)
    out = np.zeros((nfft, nfft))
    pixel_m = D_MM / 1000 / NPUP
    for _ in range(frames):
        screen = np.zeros_like(p)
        if r0_mm:
            big = kolmogorov_screen(NPUP * 4, pixel_m, r0_mm / 1000)
            screen = big[:NPUP, :NPUP]
            if not keep_tilt:
                screen = remove_tilt(screen, u, v, p)  # guiding/recentring removes image motion
        for lam, w in zip(WAVELENGTHS_NM, WEIGHTS):
            phase = 2 * np.pi * wavefront_waves_550 * 550 / lam + screen * 550 / lam
            field = np.zeros((nfft, nfft), complex)
            field[:NPUP, :NPUP] = p * np.exp(1j * phase)
            img = np.abs(np.fft.fftshift(np.fft.fft2(field))) ** 2
            # sampling scales with wavelength: lambda*F per pixel; resample by zoom about centre
            out += w * rescale(img, lam / 550)
    return out / out.sum()  # normalise to total flux, so images share one exposure


def rescale(img, s):
    """Rescale an image about its centre by factor s (bilinear)."""
    n = img.shape[0]
    c = n / 2
    idx = (np.arange(n) - c) / s + c
    i0 = np.clip(np.floor(idx).astype(int), 0, n - 2)
    t = idx - i0
    rows = img[i0] * (1 - t)[:, None] + img[i0 + 1] * t[:, None]
    return rows[:, i0] * (1 - t)[None, :] + rows[:, i0 + 1] * t[None, :]


def crop(img, size):
    n = img.shape[0]
    a = n // 2 - size // 2
    return img[a:a + size, a:a + size]


def to_uint8(img, out_px, softening):
    """Detector noise, asinh display stretch, resize to out_px."""
    photons = 40000.0
    noisy = RNG.poisson(np.clip(img, 0, None) * photons) + RNG.normal(0, 6, img.shape)
    noisy = np.clip(noisy / photons, 0, None)
    disp = np.arcsinh(noisy / softening) / np.arcsinh(1 / softening)
    im = Image.fromarray((np.clip(disp, 0, 1) * 255).astype(np.uint8))
    return im.resize((out_px, out_px), Image.BILINEAR)


def main(outdir):
    out_px = 420
    # Out of focus: ~10 waves RMS defocus (about 1/3 mm at the focuser on f/6), pupil sampled 2x
    defocus = 3.0
    coma = 0.3
    scale = None
    for name, cx in (("defocus-after", 0.0), ("defocus-before", coma)):
        _, _, rho, theta, _ = pupil_grid(NPUP)
        w = zernike_wavefront(rho, theta, defocus=defocus, coma_x=cx, coma_y=-0.4 * cx)
        img = psf(w, nfft=NPUP * 2, frames=24, r0_mm=110)
        scale = scale or 1 / np.percentile(img, 99.8)  # same exposure for both images
        to_uint8(crop(img * scale, 260), out_px, softening=0.8).save(f"{outdir}/{name}.png")
        print("saved", name)
    # In focus: Q = 8 (8 samples per lambda*F), crop to about +-12 lambda*F
    scale = None
    for name, cx in (("focus-after", 0.0), ("focus-before", 0.09)):
        _, _, rho, theta, _ = pupil_grid(NPUP)
        w = zernike_wavefront(rho, theta, coma_x=cx, coma_y=-0.4 * cx)
        img = psf(w, nfft=NPUP * 8, frames=1)
        scale = scale or 1 / img.max()
        img = img * scale
        to_uint8(crop(img, 200), out_px, softening=0.04).save(f"{outdir}/{name}.png")
        print("saved", name)


if __name__ == "__main__":
    main(sys.argv[1])
