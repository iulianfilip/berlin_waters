# Berlin Waters personal trial website

This independent local checkout publishes the personal trial at:

<https://iulianfilip.github.io/berlin_waters/>

Repository: <https://github.com/iulianfilip/berlin_waters>

The page is marked **Under construction**. Dataset download links and citation details remain pending. The DLR-KN repository is managed separately.

## Local preview

From this repository root:

```bash
python3 -m http.server 8000 --directory docs
```

Open <http://localhost:8000>. Stop the server with Ctrl+C.

## Publish the trial

In this personal repository, open Settings → Pages. Under Build and deployment, choose Deploy from a branch, select `main` and `/docs`, then Save. Once configured, pushes to `main` publish changes from `docs/`.

Git pushes alone cannot activate Pages for the first time; the repository owner must configure Pages in settings or through an authenticated administration API.

## Files

- `index.html`: overview, sensor summary, eight scenes, and resource links.
- `style.css`: responsive layout and the trial notice.
- `script.js`: scene selection and on-demand animated previews.
- `assets/`: optimized copies of the source figures. `provenance.json` records the source paths and hashes.

No build step or package installation is required. All local asset links are relative and work under `/berlin_waters/`. Scene descriptions and statistics follow the root README. Animations retain the original 400 × 225 resolution and timing and play only when requested. No analytics, external fonts, or map services are used.
