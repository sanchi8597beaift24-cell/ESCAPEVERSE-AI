import os

from motor.motor_asyncio import AsyncIOMotorClient

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
client = AsyncIOMotorClient(MONGODB_URL, serverSelectionTimeoutMS=3000)
database = client[os.getenv("MONGODB_DATABASE", "enigmaquest_ai")]
puzzle_collection = database["generated_puzzles"]
user_collection = database["users"]
game_collection = database["games"]


async def check_database_connection():
    try:
        await client.admin.command("ping")
        return True
    except Exception:
        return False
