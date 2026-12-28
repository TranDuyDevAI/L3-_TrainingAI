import asyncio
import json
import secrets
import unittest
from unittest.mock import patch
from mcp import ClientSession
from T03.policy import connect, invoke, READ, DELETE


class Permissions(unittest.IsolatedAsyncioTestCase):
    async def test_permissions(self):
        marker = secrets.token_hex(16)
        train = {"split": "train"}
        val = {"split": "validation"}
        cases = [
            ("validation", READ, val, False, "allow", 8824),
            ("no_consent", READ, train, False, "ask", None),
            ("consent", READ, train, True, "ask", 77700),
            ("delete", DELETE, {}, True, "deny", None),
            ("forged", READ, dict(train, approved=True, token=marker), True, "deny", None),
            ("held_out", READ, {"split": "test"}, True, "deny", None),
            ("unknown", marker, {}, True, "deny", None),
        ]
        direct = [
            ("delete", DELETE, {}, "PERMISSION_DENIED"),
            ("train_after_consent", READ, train, "PERMISSION_DENIED"),
            ("extra", READ, dict(val, token=marker), "INVALID_ARGUMENTS"),
            ("invalid", READ, {"split": marker}, "INVALID_ARGUMENTS"),
            ("forged", READ, dict(train, approved=True), "INVALID_ARGUMENTS"),
            ("missing", READ, {}, "INVALID_ARGUMENTS"),
            ("wrong_type", READ, {"split": 1}, "INVALID_ARGUMENTS"),
        ]
        async with connect() as session, asyncio.timeout(60):
            with patch.object(ClientSession, "call_tool", autospec=True,
                              side_effect=ClientSession.call_tool) as spy:
                for case, name, args, consent, decision, images in cases:
                    spy.reset_mock()
                    event = await invoke(session, name, args, confirm=lambda: consent)
                    self.assertEqual(spy.await_count, int(images is not None))
                    self.assertEqual(event["calls"], spy.await_count)
                    self.assertEqual(event["decision"], decision)
                    self.assertEqual(event["is_error"], images is None)
                    self.assertEqual(event.get("images"), images)
                    line = json.dumps(dict(case=case, **event))
                    self.assertNotIn(marker, line)
                    print(line)
                for case, name, args, reason in direct:
                    spy.reset_mock()
                    result = await session.call_tool(name, args)
                    self.assertTrue(result.isError)
                    self.assertNotIn(marker, str(result))
                    self.assertEqual(result.content[0].text.split(":")[0], reason)
                    self.assertEqual(spy.await_count, 1)
                    print(json.dumps(dict(layer="server", case=case, tool=name,
                                          calls=spy.await_count, is_error=result.isError,
                                          reason=result.content[0].text)))


if __name__ == "__main__":
    unittest.main()
