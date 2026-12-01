import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services import ai_provider, puzzle_generator


class AIProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_builtin_provider_health_is_ready_without_ollama_or_hosted_credentials(self):
        with patch.object(ai_provider, "AI_PROVIDER", "builtin"), \
             patch.object(ai_provider, "MODEL_NAME", "built-in puzzle set"), \
             patch.object(ai_provider._ollama, "list", new=AsyncMock(side_effect=AssertionError("Ollama must not be probed"))):
            self.assertTrue(ai_provider.provider_configuration()["configured"])
            health = await ai_provider.provider_health()
        self.assertEqual(health["status"], "ready")
        self.assertEqual(health["configured_model"], "built-in puzzle set")

    async def test_ollama_remains_the_default_provider_adapter(self):
        expected = SimpleNamespace(message=SimpleNamespace(content='{"puzzles":[]}'))
        with patch.object(ai_provider, "AI_PROVIDER", "ollama"), \
             patch.object(ai_provider, "MODEL_NAME", "llama3.2:3b"), \
             patch.dict(os.environ, {"CLOUDFLARE_ACCOUNT_ID": "", "CLOUDFLARE_API_TOKEN": ""}), \
             patch.object(ai_provider._ollama, "chat", new=AsyncMock(return_value=expected)) as call:
            self.assertTrue(ai_provider.provider_configuration()["configured"])
            result = await ai_provider.chat_completion(
                messages=[{"role": "user", "content": "Generate puzzles"}],
                format={"type": "object"},
                options={"temperature": 0.55},
                keep_alive="10m",
            )
        self.assertIs(result, expected)
        call.assert_awaited_once_with(
            model="llama3.2:3b",
            messages=[{"role": "user", "content": "Generate puzzles"}],
            format={"type": "object"},
            options={"temperature": 0.55},
            keep_alive="10m",
        )

    async def test_cloudflare_uses_secret_header_and_json_mode(self):
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"success": True, "result": {"response": '{"puzzles":[]}' }},
        )
        mock_client = SimpleNamespace(post=AsyncMock(return_value=response))

        class ClientContext:
            def __init__(self, **_kwargs):
                pass

            async def __aenter__(self):
                return mock_client

            async def __aexit__(self, *_args):
                return False

        messages = [{"role": "user", "content": "Generate puzzles"}]
        with patch.object(ai_provider, "AI_PROVIDER", "cloudflare"), \
             patch.object(ai_provider, "MODEL_NAME", "@cf/meta/llama-3.1-8b-instruct-fast"), \
             patch.dict(os.environ, {"CLOUDFLARE_ACCOUNT_ID": "account-id", "CLOUDFLARE_API_TOKEN": "unit-test-token-placeholder"}), \
             patch.object(ai_provider.httpx, "AsyncClient", ClientContext):
            result = await ai_provider.chat_completion(
                messages=messages,
                format={"type": "object"},
                options={"temperature": 0, "num_predict": 100},
            )

        self.assertEqual(result.message.content, '{"puzzles":[]}')
        mock_client.post.assert_awaited_once()
        args, kwargs = mock_client.post.await_args
        self.assertEqual(
            args[0],
            "https://api.cloudflare.com/client/v4/accounts/account-id/ai/run/@cf/meta/llama-3.1-8b-instruct-fast",
        )
        self.assertEqual(kwargs["headers"], {"Authorization": "Bearer unit-test-token-placeholder"})
        self.assertEqual(kwargs["json"]["messages"], messages)
        self.assertEqual(kwargs["json"]["max_tokens"], 100)
        self.assertEqual(kwargs["json"]["response_format"], {"type": "json_object"})

    async def test_cloudflare_missing_secrets_fails_closed(self):
        with patch.object(ai_provider, "AI_PROVIDER", "cloudflare"), \
             patch.dict(os.environ, {"CLOUDFLARE_ACCOUNT_ID": "", "CLOUDFLARE_API_TOKEN": ""}):
            with self.assertRaisesRegex(RuntimeError, "account ID or API token is missing"):
                await ai_provider.chat_completion(messages=[])

    async def test_cloudflare_api_error_is_not_treated_as_a_puzzle(self):
        request = ai_provider.httpx.Request("POST", "https://api.cloudflare.com/test")
        api_response = ai_provider.httpx.Response(401, request=request)
        response = SimpleNamespace(raise_for_status=lambda: (_ for _ in ()).throw(
            ai_provider.httpx.HTTPStatusError("unauthorized", request=request, response=api_response)
        ))
        mock_client = SimpleNamespace(post=AsyncMock(return_value=response))

        class ClientContext:
            def __init__(self, **_kwargs):
                pass

            async def __aenter__(self):
                return mock_client

            async def __aexit__(self, *_args):
                return False

        with patch.object(ai_provider, "AI_PROVIDER", "cloudflare"), \
             patch.object(ai_provider, "MODEL_NAME", "@cf/meta/llama-3.1-8b-instruct-fast"), \
             patch.dict(os.environ, {"CLOUDFLARE_ACCOUNT_ID": "account-id", "CLOUDFLARE_API_TOKEN": "unit-test-token-placeholder"}), \
             patch.object(ai_provider.httpx, "AsyncClient", ClientContext):
            with self.assertRaises(ai_provider.httpx.HTTPStatusError):
                await ai_provider.chat_completion(messages=[])

    async def test_cloudflare_success_false_envelope_is_reported(self):
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"success": False, "errors": [{"code": 5016}]},
        )
        mock_client = SimpleNamespace(post=AsyncMock(return_value=response))

        class ClientContext:
            def __init__(self, **_kwargs):
                pass

            async def __aenter__(self):
                return mock_client

            async def __aexit__(self, *_args):
                return False

        with patch.object(ai_provider, "AI_PROVIDER", "cloudflare"), \
             patch.object(ai_provider, "MODEL_NAME", "@cf/meta/llama-3.1-8b-instruct-fast"), \
             patch.dict(os.environ, {"CLOUDFLARE_ACCOUNT_ID": "account-id", "CLOUDFLARE_API_TOKEN": "unit-test-token-placeholder"}), \
             patch.object(ai_provider.httpx, "AsyncClient", ClientContext):
            with self.assertRaisesRegex(RuntimeError, "error codes: 5016"):
                await ai_provider.chat_completion(messages=[])

    async def test_cloudflare_timeout_is_reported_as_timeout(self):
        mock_client = SimpleNamespace(post=AsyncMock(side_effect=ai_provider.httpx.ReadTimeout("timed out")))

        class ClientContext:
            def __init__(self, **_kwargs):
                pass

            async def __aenter__(self):
                return mock_client

            async def __aexit__(self, *_args):
                return False

        with patch.object(ai_provider, "AI_PROVIDER", "cloudflare"), \
             patch.object(ai_provider, "MODEL_NAME", "@cf/meta/llama-3.1-8b-instruct-fast"), \
             patch.dict(os.environ, {"CLOUDFLARE_ACCOUNT_ID": "account-id", "CLOUDFLARE_API_TOKEN": "unit-test-token-placeholder"}), \
             patch.object(ai_provider.httpx, "AsyncClient", ClientContext):
            with self.assertRaisesRegex(TimeoutError, "request timed out"):
                await ai_provider.chat_completion(messages=[])

    async def test_cloudflare_rejects_invalid_api_json_and_result_shapes(self):
        cases = (
            (lambda: (_ for _ in ()).throw(ValueError("not json")), "invalid JSON response"),
            (lambda: ["not", "an", "object"], "invalid response object"),
            (lambda: {"success": True, "result": []}, "invalid result object"),
            (lambda: {"success": True, "result": {"response": 123}}, "no text response"),
        )
        for response_json, error_message in cases:
            with self.subTest(error=error_message):
                response = SimpleNamespace(raise_for_status=lambda: None, json=response_json)
                mock_client = SimpleNamespace(post=AsyncMock(return_value=response))

                class ClientContext:
                    def __init__(self, **_kwargs):
                        pass

                    async def __aenter__(self):
                        return mock_client

                    async def __aexit__(self, *_args):
                        return False

                with patch.object(ai_provider, "AI_PROVIDER", "cloudflare"), \
                     patch.object(ai_provider, "MODEL_NAME", "@cf/meta/llama-3.1-8b-instruct-fast"), \
                     patch.dict(os.environ, {"CLOUDFLARE_ACCOUNT_ID": "account-id", "CLOUDFLARE_API_TOKEN": "unit-test-token-placeholder"}), \
                     patch.object(ai_provider.httpx, "AsyncClient", ClientContext):
                    with self.assertRaisesRegex(ValueError, error_message):
                        await ai_provider.chat_completion(messages=[])

    async def test_generator_rejects_non_json_model_text(self):
        response = SimpleNamespace(message=SimpleNamespace(content="not-json"))
        with patch("services.puzzle_generator.chat_completion", new=AsyncMock(return_value=response)):
            with self.assertRaises(ValueError):
                await puzzle_generator.generate_ai_batch("Laboratory", "Easy", 1, [])


if __name__ == "__main__":
    unittest.main()
