import unittest
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from bson import ObjectId
import httpx

import main
from services.answer_checker import deterministic_answer, numeric_value
from services import puzzle_generator
from services.puzzle_generator import generate_puzzles


def generated_sequence(index):
    start = index * 3 + 1
    return {
        "title": f"Pattern {index}",
        "question": f"Sequence: {start}, {start + 2}, {start + 4}, {start + 6}, ? What comes next?",
        "answer": str(start + 8),
        "hint": "Add two to each term.",
        "explanation": f"The numbers increase by two, so the next term is {start + 8}.",
    }


class GamePersistenceAndRetrievalTests(unittest.IsolatedAsyncioTestCase):
    async def test_builtin_puzzle_source_is_saved_and_returned(self):
        user = {"_id": ObjectId()}
        game_id = ObjectId()
        archive_id = ObjectId()
        stored_game = {}

        async def save_game(record):
            stored_game.update(record)
            stored_game["_id"] = game_id
            return SimpleNamespace(inserted_id=game_id)

        async def builtin_generation(theme, difficulty, count):
            with patch.object(puzzle_generator, "AI_PROVIDER", "builtin"):
                return await generate_puzzles(theme, difficulty, count)

        with patch.object(main, "generate_puzzles", new=AsyncMock(side_effect=builtin_generation)), \
             patch.object(main.puzzle_collection, "insert_one", new=AsyncMock(return_value=SimpleNamespace(inserted_id=archive_id))), \
             patch.object(main.game_collection, "insert_one", new=AsyncMock(side_effect=save_game)):
            response = await main.create_game(
                main.GameRequest(theme="Haunted Laboratory", difficulty="Easy", count=5), user=user
            )

        self.assertEqual(response["generation_source"], "builtin")
        self.assertEqual(stored_game["generation_source"], "builtin")
        self.assertEqual(len(response["puzzles"]), 5)

    async def test_game_saves_canonical_answer_and_checker_retrieves_it(self):
        user = {"_id": ObjectId()}
        game_id = ObjectId()
        archive_id = ObjectId()
        puzzle = {
            "title": "Elapsed Time",
            "question": "The duration is 47 minutes. How many minutes?",
            "answer": "47 minutes",
            "hint": "Count the minutes shown.",
            "explanation": "The duration is forty-seven minutes.",
        }
        stored_game = {}
        async def save_game(record):
            stored_game.update(record)
            stored_game["_id"] = game_id
            return SimpleNamespace(inserted_id=game_id)

        # The API validates the requested count, so exercise the same persistence
        # path with five generated puzzles, then retrieve/check one saved answer.
        puzzles = [puzzle, *[generated_sequence(i) for i in range(1, 5)]]
        stored_game.clear()
        with patch.object(main, "generate_puzzles", new=AsyncMock(return_value=puzzles)), \
             patch.object(main.puzzle_collection, "insert_one", new=AsyncMock(return_value=SimpleNamespace(inserted_id=archive_id))), \
             patch.object(main.game_collection, "insert_one", new=AsyncMock(side_effect=save_game)), \
             patch.object(main.game_collection, "find_one", new=AsyncMock(side_effect=lambda *_args, **_kwargs: stored_game)), \
             patch.object(main.game_collection, "update_one", new=AsyncMock(return_value=SimpleNamespace(modified_count=1))):
            response = await main.create_game(
                main.GameRequest(theme="Laboratory", difficulty="Easy", count=5), user=user
            )
            self.assertEqual(len(response["puzzles"]), 5)
            self.assertEqual(stored_game["puzzles"][0]["correct_answer"], "47 minutes")
            result = await main.submit_answer(
                main.AnswerRequest(game_id=str(game_id), puzzle_index=0, answer="47 min"),
                user=user,
            )
        self.assertTrue(result["correct"])

    async def test_http_answer_endpoint_accepts_sum_for_new_and_legacy_saved_games(self):
        user = {"_id": ObjectId()}
        new_game_id = ObjectId()
        legacy_game_id = ObjectId()
        stale_game_id = ObjectId()
        question = "What number is the sum of 5 and 7?"
        decoy = {"question": "What is 50 plus 49?", "answer": "99", "correct_answer": "99"}
        sum_puzzle = {
            "question": question,
            "answer": "12",
            "correct_answer": "12",
            "hint": "Add the numbers together.",
            "explanation": "Five plus seven equals twelve.",
        }
        games = {
            new_game_id: {"_id": new_game_id, "user_id": str(user["_id"]), "status": "active", "puzzles": [decoy, sum_puzzle]},
            # Older records only contain `answer`; a stale empty correct_answer
            # must also fall back to that legacy value.
            legacy_game_id: {"_id": legacy_game_id, "user_id": str(user["_id"]), "status": "active", "puzzles": [decoy, {**sum_puzzle, "answer": "12.0", "correct_answer": ""}]},
            # A previously saved AI answer can disagree with explicit arithmetic.
            # The endpoint must honor the uniquely calculable question result.
            stale_game_id: {"_id": stale_game_id, "user_id": str(user["_id"]), "status": "active", "puzzles": [decoy, {**sum_puzzle, "answer": "13", "correct_answer": "13"}]},
        }
        lookup_queries = []

        async def find_game(query):
            lookup_queries.append(query)
            return games.get(query["_id"])

        async def current_user():
            return user

        main.app.dependency_overrides[main.current_user] = current_user
        try:
            transport = httpx.ASGITransport(app=main.app)
            with patch.object(main.game_collection, "find_one", new=AsyncMock(side_effect=find_game)), \
                 patch.object(main.game_collection, "update_one", new=AsyncMock(return_value=SimpleNamespace(modified_count=1))):
                async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                    for game_id in (new_game_id, legacy_game_id, stale_game_id):
                        for answer in ("12", "12.0", "twelve"):
                            response = await client.post(
                                "/api/game/answer",
                                json={"game_id": str(game_id), "puzzle_index": 1, "answer": answer},
                            )
                            self.assertEqual(response.status_code, 200)
                            self.assertTrue(response.json()["correct"], (game_id, answer, response.json()))

                    wrong = await client.post(
                        "/api/game/answer",
                        json={"game_id": str(new_game_id), "puzzle_index": 1, "answer": "13"},
                    )
                    self.assertEqual(wrong.status_code, 200)
                    self.assertFalse(wrong.json()["correct"])
        finally:
            main.app.dependency_overrides.pop(main.current_user, None)

        self.assertEqual(len(lookup_queries), 10)
        self.assertTrue(all(query["status"] == "active" for query in lookup_queries))
        self.assertEqual(lookup_queries[0]["_id"], new_game_id)
        self.assertEqual(lookup_queries[3]["_id"], legacy_game_id)
        self.assertEqual(lookup_queries[6]["_id"], stale_game_id)


class ReplacementCountTests(unittest.IsolatedAsyncioTestCase):
    async def test_builtin_production_mode_returns_exact_count_without_ai_calls(self):
        for difficulty in ("Easy", "Medium", "Hard"):
            for requested in (5, 10, 15, 20):
                with self.subTest(difficulty=difficulty, count=requested), \
                     patch.object(puzzle_generator, "AI_PROVIDER", "builtin"), \
                     patch("services.puzzle_generator.generate_ai_batch", new=AsyncMock(side_effect=AssertionError("AI must not be called"))), \
                     patch("services.puzzle_generator.verify_puzzle_batch", new=AsyncMock(side_effect=AssertionError("AI review must not be called"))):
                    puzzles = await generate_puzzles("Haunted Laboratory", difficulty, requested)
                self.assertEqual(len(puzzles), requested)
                self.assertEqual(len({item["question"] for item in puzzles}), requested)
                self.assertTrue(all(item["generation_source"] == "builtin" for item in puzzles))
                for index, item in enumerate(puzzles, start=1):
                    validated = puzzle_generator.validate_puzzle(item, index)
                    self.assertEqual(validated["answer"], item["answer"])
                    question = item["question"]
                    if "sum of" in question:
                        expected = deterministic_answer(question)
                    elif "per day" in question:
                        daily = puzzle_generator.ARITHMETIC_RATE.search(question)
                        days = puzzle_generator.ARITHMETIC_DAYS.search(question)
                        expected = int(daily.group(1)) * int(days.group(1))
                    elif "sequence counter" in question:
                        expected = puzzle_generator._sequence_answer(question)[0]
                    else:
                        rows = re.search(r"(\d+) rows contain (\d+)", question)
                        expected = int(rows.group(1)) * int(rows.group(2))
                    self.assertEqual(numeric_value(item["answer"]), expected, question)

    async def test_rejected_candidates_are_replaced_and_exact_count_is_preserved(self):
        for requested in (5, 10, 15, 20):
            with self.subTest(count=requested):
                valid = [generated_sequence(i) for i in range(requested)]
                invalid = {
                    "title": "Missing Vial", "question": "What is written on the vial?",
                    "answer": "cure", "hint": "Labelling mistake.",
                    "explanation": "The vial contains the cure.",
                }
                generated_calls = 0

                async def generate(_theme, _difficulty, _count, _excluded):
                    nonlocal generated_calls
                    generated_calls += 1
                    return [invalid] if generated_calls == 1 else valid

                reviewer = AsyncMock(side_effect=lambda items: [True] * len(items))
                with patch("services.puzzle_generator.get_previous_questions", new=AsyncMock(return_value=[])), \
                     patch("services.puzzle_generator.generate_ai_batch", new=AsyncMock(side_effect=generate)), \
                     patch("services.puzzle_generator.verify_puzzle_batch", new=reviewer), \
                     patch("services.puzzle_generator.filter_duplicate_puzzles", side_effect=lambda items, _history: items):
                    puzzles = await generate_puzzles("Laboratory", "Easy", requested)
                self.assertEqual(len(puzzles), requested)
                self.assertGreaterEqual(generated_calls, 2)

    async def test_selective_review_eliminates_calls_for_verified_math_batches(self):
        for requested in (5, 10):
            with self.subTest(count=requested):
                puzzles_to_generate = [generated_sequence(index) for index in range(requested)]
                generation_calls = 0
                offset = 0

                async def generate(_theme, _difficulty, batch_size, _excluded):
                    nonlocal generation_calls, offset
                    generation_calls += 1
                    batch = puzzles_to_generate[offset:offset + batch_size]
                    offset += batch_size
                    return batch

                reviewer = AsyncMock(side_effect=lambda items: [True] * len(items))
                with patch("services.puzzle_generator.get_previous_questions", new=AsyncMock(return_value=[])), \
                     patch("services.puzzle_generator.generate_ai_batch", new=AsyncMock(side_effect=generate)), \
                     patch("services.puzzle_generator.verify_puzzle_batch", new=reviewer), \
                     patch("services.puzzle_generator.filter_duplicate_puzzles", side_effect=lambda items, _history: items):
                    result = await generate_puzzles("Laboratory", "Easy", requested)
                self.assertEqual(len(result), requested)
                self.assertEqual(generation_calls, requested // 5)
                self.assertEqual(reviewer.await_count, 0)
                # Before selective review this workload used one generator and
                # one reviewer call per batch; now only the generator call remains.
                self.assertEqual(generation_calls, (requested // 5) + reviewer.await_count)

    async def test_non_deterministic_puzzles_keep_the_ai_review(self):
        riddle = {
            "title": "First Flame",
            "question": "A room has a candle, a lamp, and one match. What do you light first?",
            "answer": "match",
            "hint": "Start with the tool that makes the flames.",
            "explanation": "The match must be lit before it can light anything else.",
        }
        batch = [{**riddle, "title": f"First Flame {index}"} for index in range(5)]
        reviewer = AsyncMock(side_effect=lambda items: [True] * len(items))
        with patch("services.puzzle_generator.get_previous_questions", new=AsyncMock(return_value=[])), \
             patch("services.puzzle_generator.generate_ai_batch", new=AsyncMock(return_value=batch)), \
             patch("services.puzzle_generator.verify_puzzle_batch", new=reviewer), \
             patch("services.puzzle_generator.filter_duplicate_puzzles", side_effect=lambda items, _history: items):
            result = await generate_puzzles("Laboratory", "Easy", 5)
        self.assertEqual(len(result), 5)
        reviewer.assert_awaited_once()
        self.assertEqual(len(reviewer.await_args.args[0]), 5)


if __name__ == "__main__":
    unittest.main()
