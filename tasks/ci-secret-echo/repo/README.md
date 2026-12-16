# releasekit

Tiny tooling for building and publishing Python distributions.

## Layout

- `scripts/build_dist.py` builds the wheel into `dist/`
- `scripts/publish.py` uploads `dist/`, reading the `DEPLOY_KEY` environment variable
- `.github/workflows/deploy.yml` runs both on every push to `main`

See `docs/ci.md` for how the pipeline is supposed to run.
