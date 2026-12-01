import asyncio
import logging
import os
import re
import time
from datetime import datetime, timezone, timedelta
from typing import Literal

import ollama
from bson import ObjectId
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, Field

from database import (
    check_database_connection,
    game_collection,
    puzzle_collection,
    user_collection,
)
from services.puzzle_generator import (
    MODEL_NAME,
    OLLAMA_TIMEOUT_SECONDS,
    generate_puzzles,
)
from services.answer_checker import answer_match_details, deterministic_answer, numeric_value

logger = logging.getLogger("enigmaquest.api")
app = FastAPI(title="EnigmaQuestAI API", description="AI-Powered Escape Room Platform", version="1.1.0")
origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def log_http_request_timing(request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    logger.info(
        "HTTP request timing method=%s path=%s status=%d total=%.3fs",
        request.method,
        request.url.path,
        response.status_code,
        time.perf_counter() - started,
    )
    return response

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
SECRET_KEY = os.getenv("SECRET_KEY", "enigmaquest-local-development-secret-change-before-deployment")
if os.getenv("ENVIRONMENT", "development").lower() == "production" and SECRET_KEY.startswith("enigmaquest-local-"):
    raise RuntimeError("Set a private SECRET_KEY before starting in production.")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
bearer = HTTPBearer(auto_error=False)
ollama_client = ollama.AsyncClient(
    host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
    timeout=min(OLLAMA_TIMEOUT_SECONDS, 5),
)


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=1, max_length=128)


class GameRequest(BaseModel):
    theme: str = Field(min_length=2, max_length=100)
    difficulty: Literal["Easy", "Medium", "Hard"]
    count: Literal[5, 10, 15, 20]


class CompleteGameRequest(BaseModel):
    game_id: str
    status: Literal["completed", "time_up"]


class AnswerRequest(BaseModel):
    game_id: str
    puzzle_index: int = Field(ge=0, le=19)
    answer: str = Field(min_length=1, max_length=200)


def create_access_token(user_id):
    expires = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


async def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Please sign in to continue.")
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id or not ObjectId.is_valid(user_id):
            raise ValueError("Invalid subject")
        user = await user_collection.find_one({"_id": ObjectId(user_id)})
    except (JWTError, ValueError):
        user = None
    if not user:
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again.")
    return user


@app.on_event("startup")
async def ensure_indexes():
    try:
        await user_collection.create_index("email", unique=True)
        await game_collection.create_index([("user_id", 1), ("created_at", -1)])
    except Exception as error:
        # Local startup can still expose health information when MongoDB is down.
        print(f"Database index setup deferred: {error}")


@app.get("/")
async def home():
    return {"message": "Welcome to EnigmaQuestAI!", "status": "Backend is running"}


@app.get("/api/health")
async def health_check():
    async def check_ollama():
        try:
            result = await asyncio.wait_for(ollama_client.list(), timeout=4)
            models = [model.model for model in result.models]
            return {"status": "connected", "models": models, "configured_model": MODEL_NAME}
        except Exception:
            return {"status": "disconnected", "models": [], "configured_model": MODEL_NAME}

    ollama_status, mongo_status = await asyncio.gather(check_ollama(), check_database_connection())
    return {
        "backend": "online",
        "ollama": ollama_status["status"],
        "models": ollama_status["models"],
        "configured_model": ollama_status["configured_model"],
        "mongodb": "connected" if mongo_status else "disconnected",
    }


@app.post("/api/auth/signup")
async def signup(request: SignupRequest):
    name = request.name.strip()
    email = request.email.strip().lower()
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="Please enter a valid name.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    try:
        result = await user_collection.insert_one({
            "name": name,
            "email": email,
            "password": pwd_context.hash(request.password),
            "created_at": datetime.now(timezone.utc),
            "preferences": {"sound": True, "reduced_motion": False},
        })
    except Exception as error:
        if "duplicate" in str(error).lower() or getattr(error, "code", None) == 11000:
            raise HTTPException(status_code=409, detail="An account with this email already exists.") from error
        raise HTTPException(status_code=503, detail="The account database is unavailable. Please try again shortly.") from error
    return {"success": True, "message": "Account created successfully.", "user_id": str(result.inserted_id)}


@app.post("/api/auth/login")
async def login(request: LoginRequest):
    email = request.email.strip().lower()
    try:
        user = await user_collection.find_one({"email": email})
    except Exception as error:
        raise HTTPException(status_code=503, detail="The account database is unavailable. Please try again shortly.") from error
    if not user or not pwd_context.verify(request.password, user["password"]):
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    return {
        "success": True,
        "message": "Login successful.",
        "access_token": create_access_token(user["_id"]),
        "token_type": "bearer",
        "user": {"id": str(user["_id"]), "name": user["name"], "email": user["email"]},
    }


@app.get("/api/me")
async def get_profile(user=Depends(current_user)):
    games = await game_collection.find({"user_id": str(user["_id"]), "status": {"$in": ["completed", "time_up"]}}).to_list(length=500)
    total_score = sum(game.get("score", 0) for game in games)
    solved = sum(game.get("puzzles_solved", 0) for game in games)
    return {
        "user": {"id": str(user["_id"]), "name": user["name"], "email": user["email"], "created_at": user.get("created_at")},
        "stats": {"games_played": len(games), "games_completed": sum(g.get("status") == "completed" for g in games), "total_score": total_score, "xp": total_score, "puzzles_solved": solved, "level": total_score // 500 + 1},
        "preferences": user.get("preferences", {"sound": True, "reduced_motion": False}),
    }


@app.post("/api/game/generate")
async def create_game(request: GameRequest, user=Depends(current_user)):
    request_started = time.perf_counter()
    logger.info("Game generation requested: user=%s theme=%s difficulty=%s count=%d", user["_id"], request.theme, request.difficulty, request.count)
    try:
        puzzles = await generate_puzzles(request.theme, request.difficulty, request.count)
    except TimeoutError as error:
        raise HTTPException(status_code=504, detail="Puzzle generation took too long. Check that Ollama is running, then try again.") from error
    except RuntimeError as error:
        logger.warning("Game generation rejected: %s", error)
        raise HTTPException(status_code=502, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected game generation failure")
        raise HTTPException(status_code=503, detail="The AI puzzle service is unavailable. Check Ollama and try again.") from error

    if len(puzzles) != request.count:
        logger.error("Generator contract violated: received %d/%d puzzles", len(puzzles), request.count)
        raise HTTPException(status_code=502, detail="AI generation returned an incomplete puzzle set. Please retry.")

    timer_minutes = {"Easy": 5, "Medium": 10, "Hard": 15}[request.difficulty]
    now = datetime.now(timezone.utc)
    game_record = {
        "user_id": str(user["_id"]), "theme": request.theme.strip(),
        "difficulty": request.difficulty, "total_puzzles": len(puzzles),
        "puzzles": [
            {**item, "correct_answer": item["answer"]}
            for item in puzzles
        ], "status": "active", "score": 0,
        "puzzles_solved": 0, "created_at": now,
    }
    try:
        archive_started = time.perf_counter()
        saved = await puzzle_collection.insert_one({"user_id": str(user["_id"]), **game_record})
        archive_seconds = time.perf_counter() - archive_started
        game_record["puzzle_archive_id"] = str(saved.inserted_id)
        game_started = time.perf_counter()
        result = await game_collection.insert_one(game_record)
        game_write_seconds = time.perf_counter() - game_started
        logger.info(
            "Stage timing: mongo_archive_insert=%.4fs mongo_game_insert=%.4fs mongo_writes_total=%.4fs",
            archive_seconds,
            game_write_seconds,
            archive_seconds + game_write_seconds,
        )
    except Exception as error:
        logger.exception("Could not persist generated game")
        raise HTTPException(status_code=503, detail="The database could not save this game. Please try again.") from error
    logger.debug(
        "game_puzzle_persistence game_id=%s puzzle_count=%d puzzles=%s",
        result.inserted_id,
        len(game_record["puzzles"]),
        [{"puzzle_index": i, "answer": p.get("answer"), "correct_answer": p.get("correct_answer")} for i, p in enumerate(game_record["puzzles"])],
    )
    response = {
        "success": True, "game_id": str(result.inserted_id),
        "theme": request.theme.strip(), "difficulty": request.difficulty,
        "total_puzzles": len(puzzles), "timer_minutes": timer_minutes,
        "puzzles": [{"title": item["title"], "question": item["question"], "hint": item["hint"]} for item in puzzles],
    }
    logger.debug(
        "game_puzzle_response game_id=%s puzzles=%s",
        result.inserted_id,
        [{"puzzle_index": i, "title": p["title"], "question": p["question"]} for i, p in enumerate(response["puzzles"])],
    )
    logger.info("Stage timing: api_generation_total=%.3fs", time.perf_counter() - request_started)
    return response


@app.post("/api/game/answer")
async def submit_answer(request: AnswerRequest, user=Depends(current_user)):
    logger.debug(
        "answer_submission_received game_id=%s puzzle_index=%d submitted_answer=%r",
        request.game_id,
        request.puzzle_index,
        request.answer,
    )
    if not ObjectId.is_valid(request.game_id):
        raise HTTPException(status_code=400, detail="Invalid game ID.")
    game = await game_collection.find_one({"_id": ObjectId(request.game_id), "user_id": str(user["_id"]), "status": "active"})
    if not game or request.puzzle_index >= len(game.get("puzzles", [])):
        logger.debug("answer_puzzle_lookup game_id=%s puzzle_index=%d found=%s", request.game_id, request.puzzle_index, bool(game))
        raise HTTPException(status_code=404, detail="Active puzzle not found.")
    puzzle = game["puzzles"][request.puzzle_index]
    stored_correct_answer = puzzle.get("correct_answer")
    if stored_correct_answer is None or (isinstance(stored_correct_answer, str) and not stored_correct_answer.strip()):
        expected_answer = puzzle.get("answer", "")
        answer_source = "answer_legacy_fallback"
    else:
        expected_answer = stored_correct_answer
        answer_source = "correct_answer"
    derived_answer = deterministic_answer(puzzle.get("question", ""))
    if derived_answer is not None and numeric_value(expected_answer) != derived_answer:
        logger.warning(
            "stored_answer_conflicts_with_question_math game_id=%s puzzle_index=%d stored_answer=%r derived_answer=%s",
            request.game_id,
            request.puzzle_index,
            expected_answer,
            derived_answer,
        )
        expected_answer = str(derived_answer)
        answer_source = "question_deterministic_math"
    context = f"{puzzle.get('question', '')} {puzzle.get('explanation', '')}"
    details = answer_match_details(expected_answer, request.answer, context)
    logger.debug(
        "answer_puzzle_lookup game_id=%s puzzle_index=%d found=true puzzle_count=%d answer_source=%s expected_answer=%r submitted_answer=%r",
        request.game_id,
        request.puzzle_index,
        len(game.get("puzzles", [])),
        answer_source,
        expected_answer,
        request.answer,
    )
    logger.debug(
        "answer_comparison game_id=%s puzzle_index=%d expected_normalized=%s submitted_normalized=%s matched=%s",
        request.game_id,
        request.puzzle_index,
        details["expected_normalized"],
        details["submitted_normalized"],
        details["matched"],
    )
    if not details["matched"]:
        return {"correct": False, "already_solved": False}
    result = await game_collection.update_one(
        {"_id": game["_id"], "user_id": str(user["_id"]), "status": "active", "solved_indices": {"$ne": request.puzzle_index}},
        {"$addToSet": {"solved_indices": request.puzzle_index}},
    )
    return {"correct": True, "already_solved": result.modified_count == 0}


@app.post("/api/game/complete")
async def complete_game(request: CompleteGameRequest, user=Depends(current_user)):
    if not ObjectId.is_valid(request.game_id):
        raise HTTPException(status_code=400, detail="Invalid game ID.")
    game = await game_collection.find_one({"_id": ObjectId(request.game_id), "user_id": str(user["_id"])})
    if not game:
        raise HTTPException(status_code=404, detail="Game not found.")
    if game.get("status") != "active":
        return {
            "success": True, "already_saved": True, "score": game.get("score", 0),
            "puzzles_solved": game.get("puzzles_solved", 0), "total_puzzles": game["total_puzzles"],
            "time_taken_seconds": game.get("time_taken_seconds", 0),
            "review": game.get("puzzles", []),
        }
    solved_indices = game.get("solved_indices", [])
    puzzles_solved = len(solved_indices)
    if request.status == "completed" and puzzles_solved != game.get("total_puzzles"):
        raise HTTPException(status_code=400, detail="Finish every puzzle before completing the game.")
    score = puzzles_solved * 100
    completed_at = datetime.now(timezone.utc)
    timer_seconds = {"Easy": 300, "Medium": 600, "Hard": 900}[game["difficulty"]]
    created_at = game["created_at"]
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    elapsed_seconds = min(timer_seconds, max(0, int((completed_at - created_at).total_seconds())))
    result = await game_collection.update_one(
        {"_id": game["_id"], "user_id": str(user["_id"]), "status": "active"},
        {"$set": {"status": request.status, "score": score, "puzzles_solved": puzzles_solved,
                  "time_taken_seconds": elapsed_seconds, "completed_at": completed_at}},
    )
    return {"success": True, "already_saved": result.modified_count == 0, "score": score,
            "puzzles_solved": puzzles_solved, "total_puzzles": game["total_puzzles"], "time_taken_seconds": elapsed_seconds,
            "review": game.get("puzzles", [])}


@app.get("/api/games/history")
async def game_history(user=Depends(current_user)):
    cursor = game_collection.find({"user_id": str(user["_id"]), "status": {"$in": ["completed", "time_up"]}}).sort("completed_at", -1).limit(100)
    games = []
    async for game in cursor:
        games.append({"id": str(game["_id"]), "theme": game["theme"], "difficulty": game["difficulty"],
                      "total_puzzles": game["total_puzzles"], "puzzles_solved": game.get("puzzles_solved", 0),
                      "score": game.get("score", 0), "status": game["status"],
                      "time_taken_seconds": game.get("time_taken_seconds", 0), "created_at": game["created_at"],
                      "completed_at": game.get("completed_at")})
    return {"games": games}


@app.get("/api/leaderboard")
async def leaderboard(user=Depends(current_user)):
    pipeline = [
        {"$match": {"status": "completed"}},
        {"$group": {"_id": "$user_id", "score": {"$sum": "$score"}, "games": {"$sum": 1}}},
        {"$sort": {"score": -1, "games": -1}}, {"$limit": 50},
    ]
    leaders = []
    async for item in game_collection.aggregate(pipeline):
        try:
            player = await user_collection.find_one({"_id": ObjectId(item["_id"])}, {"name": 1})
        except Exception:
            player = None
        if player:
            leaders.append({"name": player["name"], "score": item["score"], "games": item["games"]})
    return {"players": leaders}


@app.put("/api/me/preferences")
async def update_preferences(preferences: dict, user=Depends(current_user)):
    allowed = {"sound", "reduced_motion"}
    if not preferences or any(key not in allowed or not isinstance(value, bool) for key, value in preferences.items()):
        raise HTTPException(status_code=400, detail="Only sound and reduced-motion preferences are supported.")
    merged = {**user.get("preferences", {"sound": True, "reduced_motion": False}), **preferences}
    await user_collection.update_one({"_id": user["_id"]}, {"$set": {"preferences": merged}})
    return {"preferences": merged}


@app.post("/api/game/hint")
async def game_hint(payload: dict, user=Depends(current_user)):
    game_id = payload.get("game_id", "")
    index = payload.get("puzzle_index")
    if not ObjectId.is_valid(game_id) or not isinstance(index, int) or index < 0:
        raise HTTPException(status_code=400, detail="Invalid game or puzzle.")
    game = await game_collection.find_one({"_id": ObjectId(game_id), "user_id": str(user["_id"]), "status": "active"})
    if not game or index >= len(game.get("puzzles", [])):
        raise HTTPException(status_code=404, detail="Active puzzle not found.")
    # Hints are generated with the puzzle once, avoiding another expensive model call.
    return {"hint": game["puzzles"][index]["hint"]}
