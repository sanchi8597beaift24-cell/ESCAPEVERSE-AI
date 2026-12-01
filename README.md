# EnigmaQuest AI

An existing React/Vite frontend with a FastAPI backend, MongoDB persistence, local Ollama puzzle generation, and a built-in puzzle mode for free hosted deployments.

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

For a deployed backend, set `ENVIRONMENT=production`, use a protected MongoDB connection, and list the exact frontend origin in `CORS_ORIGINS`. Frontend deployments can set `VITE_API_URL` at build time; see [frontend/.env.example](frontend/.env.example).

## Render free deployment

The root [render.yaml](render.yaml) defines a Free Render Python Web Service and a Render Static Site on `main`. Production uses a built-in, validated math and sequence puzzle set, so it needs no hosted AI account or API key. Every game is labeled **Built-in puzzle set** in the interface and in its saved game record. Local development still uses Ollama and `llama3.2:3b` by default. Have a parent or guardian manage hosting/database accounts if the service terms require an adult account holder.

In Render, choose **New → Blueprint** and connect `sanchi8597beaift24-cell/ESCAPEVERSE-AI`, branch `main`, with `render.yaml` at the repository root. The only value you must enter is:

| Render variable | Value |
| --- | --- |
| `MONGODB_URL` | MongoDB Atlas connection string (`mongodb+srv://...`) for this app's database user |

Render generates `SECRET_KEY`; no other secret or AI-provider credential is required. `render.yaml` sets `AI_PROVIDER=builtin` and `MONGODB_DATABASE=enigmaquest_ai`. Render supplies the backend URL to the frontend as `VITE_API_URL` and supplies the frontend origin to the backend as `CORS_ORIGINS`. The expected URLs are `https://enigmaquest-ai.onrender.com` and `https://enigmaquest-ai-api.onrender.com`; confirm Render's assigned URLs after Blueprint creation. The frontend build command is `npm ci && npm run build` (publish directory `dist`). The backend build command is `pip install -r requirements.txt`; the start command is `uvicorn main:app --host 0.0.0.0 --port $PORT`. Render's backend health check uses `/healthz`; `/api/health` also reports database and puzzle-provider status.

In Atlas, create a database user restricted to this app's database. Add the backend service's shared outbound CIDR ranges (shown in its Render **Connect → Outbound** panel) to Atlas **Network Access**. Render Free does not provide a dedicated static outbound IP; if you choose the simpler `0.0.0.0/0` rule, use a strong unique database password and restrict the database user's role. Never put the connection string in frontend settings. Local development remains `AI_PROVIDER=ollama`, `OLLAMA_HOST=http://127.0.0.1:11434`, and `OLLAMA_MODEL=llama3.2:3b` unless you explicitly change those values. The frontend's `VITE_API_URL` remains localhost by default.

### Free-tier limits

Render [Free web services](https://render.com/docs/free) may spin down after 15 minutes of inactivity and have monthly usage limits. [Atlas Free clusters](https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/) have 0.5 GB storage and operational limits. The built-in production puzzle set avoids a paid or credentialed AI dependency; local development continues using Ollama.

When `AI_PROVIDER=builtin`, the backend supplies self-contained arithmetic and sequence puzzles from built-in templates and reports `generation_source=builtin`. This mode keeps the exact requested count and runs the same puzzle validation before saving a game. With the default `AI_PROVIDER=ollama`, local development continues to use the AI batch generator, validator, and replacement loop. Render deployment must still be connected to your Atlas database and verified after you create it.
