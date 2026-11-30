# Deployment (Railway)

Sources: `frontend/Dockerfile`, `frontend/Caddyfile`, `frontend/docker-entrypoint.sh`, `backend/app/db.py`,
`backend/tests/test_deployed.py`, commits `d8a91c0`, `d5d342d`, `de5af69`, `e15a44a`.

## Layout

One Railway project, `atelier`, in the `roeichen17-bot` workspace. Railway builds from the fork
`roeichen17-bot/OwnDesign`, not from the upstream repository ([decisions](decisions.md)).

| Environment | Branch | backend | frontend |
|---|---|---|---|
| `dev` | `dev` | https://backend-dev-d2802a42.up.railway.app | https://frontend-dev-ac4f2d04.up.railway.app |
| `production` | `main` | https://backend-production-775eb20c.up.railway.app | https://frontend-production-1a1cd4b5.up.railway.app |

A push to the fork's branch deploys that environment (`git push fork dev`). **The fork is the source of truth for
this deployment** (owner's decision, 2026-11-30); upstream `JonathanZouari/OwnDesign` is not merged or pushed to.
Upstream has its own, separate Railway files (commit `39f968f`), which were not taken.

## Services

Settings live on the services, not in the repository: Railway refused `railway.json` ("Config as Code is
deprecated"), so the files were removed. Set in both environments:

- **backend:** root `/backend`, builder Railpack (runs `uv sync --locked` into `/app/.venv`, Python 3.13),
  start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, healthcheck `/health`, watch `backend/**`.
- **frontend:** root `/frontend`, builder Dockerfile, watch `frontend/**`. Caddy serves an allow-list of files
  (pages, `css`, `js`, `img`, `vendor`, `villa` without its assets). At start, `docker-entrypoint.sh` writes
  `js/config.js` from `API_URL`, `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` into `/run/atelier`; it refuses a
  missing value, any character outside `[A-Za-z0-9:/._-]`, a URL not starting with `https://`, and a trailing
  slash. The Caddyfile adds `frame-ancestors 'none'`, `nosniff`, HSTS, `Referrer-Policy`, `Permissions-Policy`,
  drops `Server`, and serves `config.js` with `no-store`.

## Variables (names only)

| Service | Variable | Where |
|---|---|---|
| backend | `ALLOWED_ORIGINS` = `https://${{frontend.RAILWAY_PUBLIC_DOMAIN}}` | both |
| backend | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY` (sealed) | both; production temporarily uses the dev project |
| backend | `OPENAI_API_KEY` (seal it), `OPENAI_MODEL` | not set: the consultant answers 503 |
| frontend | `API_URL` = `https://${{backend.RAILWAY_PUBLIC_DOMAIN}}` | both |
| frontend | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | both; production temporarily uses the dev project |

Secret values are piped with `railway variable set KEY --stdin`, never passed as arguments. Never run an
unfiltered `railway variables` or `railway run env`: they print the values.

## Rules

- **PR deploys are off** (`prDeploys` and `botPrEnvironments` false): a pull request must never run with an
  environment's secrets, as in CI ([security](security.md)).
- "Wait for CI" is off: the fork has no `ci` environment, so its CI fails and would block every deploy.
- **Supabase Auth redirect URLs list exact frontend URLs, never a wildcard on `*.up.railway.app`**, which
  anyone can host on.
- Production is meant to have its own Supabase project. **Until it does, it runs on the dev project** (owner's
  decision, 2026-11-30): production users and data mix with dev and test data, and the test suite deletes test
  accounts there.
- Deploys are manual until the Railway GitHub App is installed on the fork ([open-items](open-items.md#deployment)).

## Checking a deployment

```
DEPLOY_FRONTEND_URL=https://... DEPLOY_BACKEND_URL=https://... uv run pytest tests/test_deployed.py
```

Health, `config.js` pointing at the backend and not cached, security headers, private files returning 404,
CORS refusing foreign and look-alike origins, 401 for missing and forged tokens, the sign-in page loading
without errors. 2026-11-30: dev 6 passed; production (commit `e10415e`) 6 passed.

## Not done

See [open-items](open-items.md#deployment): a Supabase project of production's own, deploys on push, villa
assets, API docs exposed.
