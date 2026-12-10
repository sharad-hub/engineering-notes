# Engineering notes

Interactive interview-prep notes: .NET / C#, ASP.NET Core, FastAPI, Azure, microservices, system design, Kubernetes and Docker, data engineering (Spark, Databricks, Delta, Iceberg, Dremio) and more. Each lesson has explanations, interactive simulators and interview Q&A.

**Website:** https://sharad-hub.github.io/engineering-notes/ (redirects to the course site in `site/`)

## Structure

- `NN-topic/` – topic folders with the source lessons (`*.html`) and a generated topic `index.html`
- `style.css`, `deep.css`, `deep.js` – shared styles and simulator helpers
- `generate.py` – builds the topic index pages
- `build_site.py` – builds the course website into `site/` (sidebar, search, progress, dark mode)
- `site/assets/site.css`, `site/assets/site.js` – hand-written course site UI (the rest of `site/` is generated)

## Build locally

```bash
python generate.py .
python build_site.py
# open site/index.html
```

Every push to `main` rebuilds and deploys the site with GitHub Actions (`.github/workflows/pages.yml`).
