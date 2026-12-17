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
        titles = {"task_id", "keywords", "expected_keywords"}
        params = update["parameters"]
        publication = {"task_id", "expected_publication"}
        self.assertEqual([fields, titles, publication], [set(option["required"]) for option in params["oneOf"]])
        for option in params["oneOf"][:2]:
            self.assertEqual(3, option["maxProperties"])
        expected = params["properties"]["expected_publication"]
        self.assertEqual({"auto_deploy", "site_id_list", "target_dir", "publish_language"}, set(expected["required"]))
        self.assertFalse(expected["additionalProperties"])
        self.assertEqual(0, expected["properties"]["revision"]["minimum"])
        cycle = params["oneOf"][2]
        self.assertEqual("cycle", cycle["if"]["properties"]["cycle_type"]["const"])
        self.assertEqual(["revision"], cycle["then"]["properties"]["expected_publication"]["required"])
        self.assertNotIn("expected_publication", hosted["seenical.plan.update"]["parameters"]["properties"])
        self.assertEqual("string", params["properties"]["expected_keywords"]["type"])
        self.assertNotIn("expected_keywords", hosted["seenical.plan.update"]["parameters"]["properties"])
        self.assertFalse(update["parameters"]["additionalProperties"])

        run = local["seenical.plan.run"]
        self.assertEqual(hosted["seenical.plan.run"]["request"], run["request"])
        self.assertEqual({"task_id", "expected_run_revision"}, set(run["parameters"]["required"]))
        self.assertEqual(0, run["parameters"]["properties"]["expected_run_revision"]["minimum"])
        self.assertNotIn("expected_run_revision", hosted["seenical.plan.run"]["parameters"]["properties"])
        self.assertFalse(run["parameters"]["additionalProperties"])

        download = local["seenical.plan_run.download"]
        self.assertNotIn(download["tool_id"], hosted)
        self.assertEqual({"method": "GET", "path": "/app/grow_ai/download_task_run_result",
                          "arguments": "query"}, download["request"])
        self.assertEqual(["task_run_id"], download["parameters"]["required"])
        self.assertEqual(["location"], download["result_fields"])
