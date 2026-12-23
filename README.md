# OpenCollimator website

Source of the product website for [OpenCollimator](https://github.com/KMasztalerz/opencollimator),
the free and open source real-time star collimation app for telescopes.

> **Early release:** tested on hardware so far: a ZWO ASI120MC camera on macOS (Apple Silicon). Collimating a real telescope has not been tested yet. Hardware test reports are very welcome in the app's issues.
>
> **A note on how this was made.** OpenCollimator was built with Claude Opus 5.5 as a working proof of concept: it works, but it was not written by hand. Improvements and forks are welcome.

It is a plain static site (HTML, CSS, a little JavaScript, no build step) published with
GitHub Pages by `.github/workflows/pages.yml` on every push to `main`.

## Edit locally

```sh
python3 -m http.server 8000
# open http://localhost:8000
```

## Structure

| Path | What |
| --- | --- |
| `index.html` | Home page: features, supported devices, downloads, FAQ, sources |
| `docs.html` | User guide |
| `assets/style.css` | Styles, including the red light mode |
| `assets/site.js` | Red light mode, before/after slider, links to the latest GitHub release |
| `assets/*.png` | Star images computed by `tools/simulate_star_images.py` (Fourier-optics model) |
| `assets/screenshot-*.png`, `assets/demo.mp4`, `assets/icon.svg` | App screenshots, demo video and icon from the app thread |

Download buttons find the latest release of `KMasztalerz/opencollimator` through the GitHub API
and link to the `.zip`, `.dmg` or `.tar.gz` asset. Change `REPO` in `assets/site.js`
if the app repository moves.

Regenerate the star images:

```sh
pip install numpy pillow
python3 tools/simulate_star_images.py assets
```

## License

Website text and images: CC BY 4.0. Code in this repository (`assets/site.js`, `tools/`): GPL-3.0-or-later,
the same licence as the app.
