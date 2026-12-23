# Berlin Waters website

A static dataset website for GitHub Pages. No build step, package installation, or external frontend dependencies are required.

## Preview locally

From the repository root:

```bash
python3 -m http.server 8000 --directory docs
```

Open <http://localhost:8000>. Stop the server with Ctrl+C.

## Content

- `index.html`: dataset overview, sensor summary, eight scenes, and resource links.
- `style.css`: responsive layout and visual styles.
- `script.js`: scene selection and on-demand animated previews.
- `assets/`: optimized copies of the existing repository figures. `provenance.json` records the source paths, source hashes, dimensions, and animation details.

Scene descriptions and statistics follow the root `README.md`. Keep the scene rows, default preview text, and overview statistics in sync when that source changes. The JavaScript reads each scene row's `data-*` attributes; it does not duplicate scene metadata.

Animations are converted from the existing GIFs at their original 400 × 225 resolution and timing. Only a selected preview is loaded when Play preview is pressed; nothing auto-plays. The maps, still previews, and sensor image load locally. There are no analytics, third-party fonts, or map-service requests. Without JavaScript, the complete scene table and repository links remain available.

The GitHub project path is `/BerlinWaters/`. Local asset links are relative, so both the project URL and local preview work.

## Release

This directory prepares the website source; adding it does not configure GitHub Pages or change repository visibility. Keep hosting disabled until the public release.

Before release, replace the pending dataset-access and citation text with the final links and publication details. Verify the root README's dataset statistics, license, contact, and sensor summary. Do not publish unpublished access links.

When ready, configure GitHub Pages to deploy from `main` and `/docs` in the repository settings. The intended project URL is <https://dlr-kn.github.io/BerlinWaters/>. `.nojekyll` allows GitHub Pages to serve the static files directly.
