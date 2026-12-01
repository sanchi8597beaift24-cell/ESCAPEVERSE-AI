# EnigmaQuest AI

An existing React/Vite frontend with a FastAPI backend, MongoDB persistence, and AI puzzle generation through local Ollama or a separately configured hosted provider.

## Run locally on Windows PowerShell

Start MongoDB and Ollama, and make sure the `llama3.2:3b` model is available. Then open two PowerShell terminals from this project folder.

Backend terminal:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

If the existing virtual environment does not work, create one and install the listed packages:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Frontend terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The API health endpoint is `http://127.0.0.1:8000/api/health`, and interactive API docs are at `http://127.0.0.1:8000/docs`.

To check frontend code and create a production bundle:

```powershell
cd frontend
npm run lint
npm run build
```

## Configuration

Backend settings are read from environment variables. See [backend/.env.example](backend/.env.example); the example is a reference and is not automatically loaded. Set variables in the terminal or in the host configuration. For example, before starting the backend in a PowerShell terminal:

```powershell
$env:MONGODB_URL = "mongodb://localhost:27017"
$env:OLLAMA_HOST = "http://127.0.0.1:11434"
$env:OLLAMA_MODEL = "llama3.2:3b"
$env:SECRET_KEY = "use-a-long-private-random-value"
$env:CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
```

For a deployed backend, set `ENVIRONMENT=production`, create a private `SECRET_KEY`, configure a protected MongoDB connection, and list the exact frontend origin in `CORS_ORIGINS`. Frontend deployments can set `VITE_API_URL` at build time; see [frontend/.env.example](frontend/.env.example).

## Render free deployment

The root [render.yaml](render.yaml) defines a Render Static Site and a Free Python Web Service on `main`. It intentionally disables automatic deploys; deploy from Render after reviewing the changes. A parent or guardian should own and manage the Render, Atlas, and AI-provider accounts and review the providers' current terms before deployment. Cloudflare states that its websites and services are not intended for people under 18, so do not register for or operate its account yourself. Workers AI currently documents 10,000 free neurons per day; usage above that limit fails on the free plan. The API token and account ID are entered into Render as secrets and are not stored in this repository.

In Render, choose **New → Blueprint** and connect `sanchi8597beaift24-cell/ESCAPEVERSE-AI`, branch `main`, with `render.yaml` at the repository root. When prompted, set:

| Render variable | Value |
| --- | --- |
| `MONGODB_URL` | Atlas application's `mongodb+srv://...` connection string; use a database user limited to this app's database |
| `CLOUDFLARE_ACCOUNT_ID` | Account ID for the Workers AI account |
| `CLOUDFLARE_API_TOKEN` | A private token with the minimum Workers AI inference permission |

Render generates `SECRET_KEY`. The non-secret deployment configuration is declared in `render.yaml`: `AI_PROVIDER=cloudflare`, model `@cf/meta/llama-3.1-8b-instruct-fast`, and `MONGODB_DATABASE=enigmaquest_ai`. Render's generated public URLs are passed to the frontend build as `VITE_API_URL` and to the API as `CORS_ORIGINS`, so the frontend and CORS configuration follow the actual service URLs. The expected URLs from the service names are `https://enigmaquest-ai.onrender.com` and `https://enigmaquest-ai-api.onrender.com`; confirm the assigned URLs in Render after Blueprint creation. The static site build command is `npm ci && npm run build` (publish directory `dist`). The backend build command is `pip install -r requirements.txt`; its start command is `uvicorn main:app --host 0.0.0.0 --port $PORT`. Render's backend health-check URL is the API's assigned public URL plus `/healthz`; `/api/health` reports database and AI-provider status.

For Atlas network access, Render Free does not provide a fixed outbound IP allowlist. Atlas may therefore need an internet-accessible IP rule; if you use `0.0.0.0/0`, use a strong unique database password and a database user restricted to this app's database. Do not expose an Atlas credential in frontend variables. Local development still defaults to `AI_PROVIDER=ollama` and the existing `OLLAMA_HOST` / `OLLAMA_MODEL` values. The frontend's `VITE_API_URL` remains localhost by default.

### Free-tier limits

Render [describes Free web services as testing/hobby use](https://render.com/docs/free); they may spin down after 15 minutes idle (with roughly a one-minute cold start), use ephemeral local filesystems, and can be suspended when monthly usage allowances are exhausted. [Atlas Free clusters](https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/) have 0.5 GB storage and operational limits. [Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/) free usage is limited to the documented daily neuron allocation, and its standard inference data handling is described [here](https://developers.cloudflare.com/workers-ai/platform/data-usage/). These tiers suit a zero-cost demo, but they do not provide production-grade uptime or capacity guarantees.

The generator creates AI puzzles in batches, limits retries, serializes generation requests, and rejects incomplete results rather than padding a game with sample puzzles. Cloud AI inference and Render deployment must be verified after deployment; this repository has not been connected to a Render, Atlas, or hosted AI account.
