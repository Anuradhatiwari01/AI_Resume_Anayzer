# Deployment

Live: [the site](https://ai-resume-anayzer.vercel.app) and [the API health check](https://resumelens-api-lrnr.onrender.com/api/v1/health).

Database on Neon, backend on Render, frontend on Vercel. All free plans. Do them in this order, because each needs an address from the one before.

Type secrets only into the dashboards. Never put them in a file that Git tracks.

## 1. Groq

In [Data Controls](https://console.groq.com/settings/data-controls), turn on Zero Data Retention.

## 2. Neon (database)

1. Create a project in region **Singapore**.
2. Press **Connect**, turn **Connection pooling** off, and copy the connection string.

Nothing else: the backend creates the tables when it starts.

## 3. Render (backend)

1. **New**, then **Blueprint**, then choose this GitHub repository. Render reads [`render.yaml`](../render.yaml).
2. Fill in the three values it asks for:

| Name | Value |
|---|---|
| `DATABASE_URL` | The Neon connection string |
| `GROQ_API_KEY` | Your Groq key |
| `ALLOWED_ORIGINS` | `http://localhost:5173` for now |

3. Wait for the deploy, then open `https://<your-service>.onrender.com/api/v1/health`. It should show `"status":"ok"` and `"database":"ok"`.

## 4. Vercel (frontend)

1. **Add New**, then **Project**, then import the repository.
2. Set **Root Directory** to `frontend`.
3. Add the environment variable `VITE_API_URL` with the Render address, for example `https://<your-service>.onrender.com`.
4. Deploy, and copy the site's address.

`VITE_API_URL` is built into the site, so redeploy after changing it.

## 5. Connect the two

In Render, under **Environment**, set `ALLOWED_ORIGINS` to the Vercel address, for example `https://<your-site>.vercel.app`. Save; Render redeploys.

## 6. Check

1. Open the site and analyze a resume with a job description.
2. Refresh the report page: it must load again.
3. Delete the report in History.
4. In Neon's SQL editor, run `select requests from upload_usage;`. After one upload from your laptop and one from a phone on mobile data there should be two rows. One row means every visitor shares one limit.
5. Note the upload time and Render's memory graph in [Decisions](DECISIONS.md).

## Health checks

| Path under `/api/v1` | Status code | Use |
|---|---|---|
| `/health` | 200 while the server runs | Render's health check, set in `render.yaml` |
| `/ready` | 503 when the database does not answer | Monitoring, and checking a deploy by hand |

Do not point Render's health check at `/ready`. During a database outage Render would [stop sending traffic after 15 seconds and restart the service after 60](https://render.com/docs/health-checks). The restart cannot succeed, because the server updates the tables before it starts, and new deploys would be cancelled.

## Settings

| Where | Name | Purpose |
|---|---|---|
| Render | `DATABASE_URL`, `GROQ_API_KEY`, `ALLOWED_ORIGINS` | As above |
| Render | `CLIENT_IP_HEADER` | Set by `render.yaml`. Only for a proxy that overwrites the header, or visitors can fake their address |
| Render | `UPLOADS_PER_DAY`, `LLM_DAILY_LIMIT` | Optional; defaults 20 and 90 |
| Vercel | `VITE_API_URL` | The backend's address |

## Python dependencies

Docker and CI install `backend/requirements.txt` and `requirements-dev.txt`. These are lock files: every package, sub-packages included, with its version and hash. Do not edit them by hand. The packages the code uses are listed in `requirements.in` and `requirements-dev.in`.

To update, install [uv](https://docs.astral.sh/uv/) once (`pip install uv`), change the `.in` file if needed, then run both commands from `backend/`, in this order:

```powershell
uv pip compile requirements.in --universal --python-version 3.13 --generate-hashes -o requirements.txt
```

```powershell
uv pip compile requirements-dev.in --universal --python-version 3.13 --generate-hashes -c requirements.txt -o requirements-dev.txt
```

Versions already in the lock stay as they are. Add `--upgrade-package <name>` to both commands to move one package, or `--upgrade` to move everything not fixed in a `.in` file. After changing a parsing or model library, run `python -m eval`.

CI checks the locked versions against known vulnerabilities with `pip-audit`. A failure also stops Render from deploying. Upgrade the package; if no fixed release exists, check that the app cannot reach the flaw and add `--ignore-vuln <id>` in [`ci.yml`](../.github/workflows/ci.yml). Remove the ignore once a fix is out.

## What to expect on the free plans

- Render sleeps after 15 idle minutes. The next visit takes about a minute, and the site says it is waking up.
- A new push to `main` redeploys both. Render waits for CI to pass; Vercel does not.
