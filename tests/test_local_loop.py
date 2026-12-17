import json
import unittest
from pathlib import Path


API = Path(__file__).resolve().parents[1] / "skills/seenical-api"


class LocalLoopTest(unittest.TestCase):
    def test_local_operations_keep_hosted_contracts_unchanged(self):
        runtime = json.loads((API / ".seenical/runtime.json").read_text())
        self.assertNotIn("references/api/local-loop.json", runtime["tools_files"])
        hosted = {tool["tool_id"]: tool for name in runtime["tools_files"]
                  for tool in json.loads((API / name).read_text())["tools"]}
        local = {tool["tool_id"]: tool for tool in
                 json.loads((API / "references/api/local-loop.json").read_text())["tools"]}

        update = local["seenical.plan.update"]
        self.assertEqual(hosted["seenical.plan.update"]["request"], update["request"])
        fields = {"task_id", "article_prompt", "expected_article_prompt"}
        self.assertEqual(fields, set(update["parameters"]["required"]))
        self.assertEqual(fields, set(update["parameters"]["properties"]))
        self.assertFalse(update["parameters"]["additionalProperties"])

        download = local["seenical.plan_run.download"]
        self.assertNotIn(download["tool_id"], hosted)
        self.assertEqual({"method": "GET", "path": "/app/grow_ai/download_task_run_result",
                          "arguments": "query"}, download["request"])
        self.assertEqual(["task_run_id"], download["parameters"]["required"])
        self.assertEqual(["location"], download["result_fields"])
