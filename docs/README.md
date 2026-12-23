# Berlin Waters website

Published from this personal repository at <https://iulianfilip.github.io/berlin_waters/>. The DLR-KN repository is maintained separately.

## Local preview

From the repository root:

```bash
python3 -m http.server 8000 --directory docs
```

Open <http://localhost:8000>. Scene camera previews loop automatically.

## Publishing

GitHub Pages is configured to deploy `main` → `/docs`. Pushing to `main` updates the site.

## Files

- `index.html`: dataset overview, both AURORA figures, sensors and topics, eight scenes, benchmark links, access, and license.
- `benchmarks.html`: SLAM tables, segmentation figures and training settings, and GNSS tables.
- `benchmarks/sources/`: original benchmark Markdown and LaTeX sources. Historical commented table experiments remain archived, not displayed as measured results.
- `script.js`: scene selection and continuously looping previews.
- `style.css`: responsive layout.
- `assets/`: local media; `provenance.json` records source paths and hashes.

No build step or package installation is required. Links are relative and work under `/berlin_waters/`. Scientific figures retain their original bytes; scene animations retain the original resolution and timing. No analytics, external fonts, or map services are used.
