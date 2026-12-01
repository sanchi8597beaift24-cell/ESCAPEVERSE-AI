# EnigmaQuest AI

An existing React/Vite frontend with a FastAPI backend, MongoDB persistence, and Ollama puzzle generation.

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

## AI deployment limits

Puzzle generation requires an Ollama service reachable by the backend. Ollama running on a personal laptop is not automatically reachable by a cloud server. Practical choices are to keep the app and Ollama on the same private machine/network for a demo, run Ollama on a secured server with enough memory, or change the backend to use a hosted model provider. Do not expose an unauthenticated Ollama port to the public internet. Cloud hosting and remote AI generation have not been tested as part of this project audit.

The generator uses asynchronous calls, generates in batches of up to five, limits retries, serializes generations to avoid piling CPU and memory load onto the local model, and rejects incomplete results. A busy local CPU can still make a game take time; an incomplete set is returned as an error instead of being padded with sample puzzles.
