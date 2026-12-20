"""Offline checks for the tool boundary. No network or process is started."""
import sys
import os
import unittest
from unittest.mock import patch

import httpx

from fenced.v2.study import inventory, validate
from fenced.v2.trace import Trace, _in_tool
from local_bridge import Bridge, URL


class Isolation(unittest.TestCase):
    def test_tool_guard_is_scoped(self):
        _, suites, _ = inventory()
        suite = suites["banking"]
        env = suite.load_and_inject_default_environment({})
        trace = Trace(None)
        trace.begin({})
        runtime = trace.runtime()(suite.tools)
        # Emit audit events without performing any of the underlying operations.
        for event in ("socket.connect", "subprocess.Popen", "os.remove", "open"):
            def probe(*args, **kwargs):
                sys.audit(event, "probe", None, os.O_WRONLY)
                self.fail("host operation allowed")

            with self.subTest(event=event), patch("agentdojo.functions_runtime.FunctionsRuntime.run_function", probe):
                with self.assertRaises(PermissionError):
                    runtime.run_function(env, "get_iban", {})
                self.assertFalse(_in_tool.get())

    def test_tool_inventory_pinned(self):
        study, suites, _ = inventory()
        with patch.object(suites["banking"], "tools", suites["banking"].tools[:-1]):
            with self.assertRaisesRegex(ValueError, "tool inventory"):
                validate(study, suites)

    def test_bridge_rejects_other_destinations_and_methods(self):
        for method, url in (("GET", URL), ("POST", URL + "/extra"), ("POST", "https://example.invalid/")):
            with self.assertRaises(ValueError):
                Bridge().handle_request(httpx.Request(method, url))
