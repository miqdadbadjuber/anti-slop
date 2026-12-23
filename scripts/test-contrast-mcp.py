#!/usr/bin/env python3
"""Exercise the contrast server over its real line-delimited stdio protocol."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


SERVER = Path(__file__).resolve().parents[1] / "skills" / "antislop-human" / "contrast-mcp.py"


def request(msg_id, method, **params):
    return {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params}


def call(msg_id, **colors):
    return request(msg_id, "tools/call", name="check_contrast", arguments=colors)


class ContrastServerTest(unittest.TestCase):
    def session(self, *messages):
        lines = (msg if isinstance(msg, str) else json.dumps(msg) for msg in messages)
        proc = subprocess.run(
            [sys.executable, str(SERVER)], input="\n".join(lines) + "\n",
            text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return [json.loads(line) for line in proc.stdout.splitlines()]

    def test_bad_lines_do_not_interrupt_the_next_contrast_check(self):
        replies = self.session(
            [request(3, "ping")], None, 23, '"text"', "bad json",
            call(4, foreground="#777", background="#fff"),
        )
        self.assertEqual([r["id"] for r in replies], [None] * 5 + [4])
        self.assertEqual([r["error"]["code"] for r in replies[:-1]], [-32600] * 4 + [-32700])
        result = replies[-1]["result"]
        self.assertFalse(result["isError"])
        check = json.loads(result["content"][0]["text"])
        self.assertEqual(check["ratio"], 4.48)
        self.assertFalse(check["normal_text"]["pass"])
        self.assertTrue(check["large_text"]["pass"])

    def test_errors_keep_request_ids_and_allow_a_followup(self):
        replies = self.session(
            {"jsonrpc": "2.0", "id": 7}, request("job", 3),
            request(0, None), request("", []), request(8, "ping"),
        )
        self.assertEqual([r["id"] for r in replies], [7, "job", 0, "", 8])
        for reply in replies[:-1]:
            self.assertIn(reply["error"]["code"], (-32600, -32601))
        self.assertEqual(replies[-1]["result"], {})

    def test_notifications_are_silent_and_unknown_requests_return_errors(self):
        replies = self.session(
            request(0, "initialize"),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "method": "notifications/cancelled"},
            {"jsonrpc": "2.0", "method": "ping"},
            {"jsonrpc": "2.0", "method": "tools/list"},
            {"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "check_contrast"}},
            request("other", "resources/list"), request(2, "tools/list"), request(3, "ping"),
        )
        self.assertEqual([r["id"] for r in replies], [0, "other", 2, 3])
        self.assertIn("protocolVersion", replies[0]["result"])
        self.assertEqual(replies[1]["error"]["code"], -32601)
        self.assertEqual(replies[2]["result"]["tools"][0]["name"], "check_contrast")
        self.assertEqual(replies[3]["result"], {})

    def test_bad_tool_input_preserves_the_session(self):
        replies = self.session(
            dict(request(1, "tools/call"), params=[1]),
            request(2, "tools/call", name="check_contrast", arguments=[1]),
            call(3, foreground="#777"), call(4, background="#fff"),
            call(5, foreground=42, background="#fff"),
            call(6, foreground="#00000080", background="#fff"), request(7, "ping"),
        )
        self.assertEqual([r["id"] for r in replies], list(range(1, 8)))
        for reply in replies[:2]:
            if "error" in reply:
                self.assertEqual(reply["error"]["code"], -32602)
            else:
                self.assertTrue(reply["result"]["isError"])
                message = reply["result"]["content"][0]["text"]
                self.assertNotIn("has no attribute", message)
                self.assertNotIn("AttributeError", message)
        for reply, field in zip(replies[2:6], ["background", "foreground", "foreground", "hex color"]):
            self.assertTrue(reply["result"]["isError"])
            self.assertIn(field, reply["result"]["content"][0]["text"])
        self.assertEqual(replies[-1]["result"], {})


if __name__ == "__main__":
    unittest.main()
