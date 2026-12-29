"""Set STARPILOT to a trusted release checkout, then run python3 -m unittest discover -s tests."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET


class DeveloperTools(unittest.TestCase):
  def setUp(self):
    self.checkout = Path(os.environ["STARPILOT"]).resolve(strict=True)
    root = Path(__file__).resolve().parents[1]
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.repo = Path(tmp.name)
    for file in ("zerog.py", "catalog.py"):
      shutil.copy(root / file, self.repo)
    self.run_tool("create", "dashboard", "--kind", "dashboard")

  def run_tool(self, *args, success=True):
    result = subprocess.run([sys.executable, "-B", "zerog.py", *args], cwd=self.repo, timeout=30, capture_output=True, text=True,
                            env=dict(os.environ, STARPILOT=str(self.checkout)))
    self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
    return json.loads(result.stdout if success else result.stderr)

  def test_settings(self):
    settings = self.repo / "settings.json"
    for value in ({"unknown": True}, {"active": 1}):
      settings.write_text(json.dumps(value))
      error = self.run_tool("preview", "dashboard", "--settings", str(settings), success=False)
      self.assertIn("invalid value", error["error"])
    settings.write_text('{"active": false}')
    skipped = self.run_tool("simulate", "dashboard", "--settings", str(settings), "--allow-code")
    self.assertEqual(skipped["results"], [])
    self.assertIn("active", skipped["skipped"])

  def test_preview_retains_last_output(self):
    service = self.repo / "modules/dashboard/files/extension/service.py"
    service.write_text('def handle(event, data, context):\n  if event == "startup":\n    return {"value": "<test>", "history": [2, 3, 1]}\n')
    result = self.run_tool("simulate", "dashboard", "--allow-code")
    self.assertEqual([row["event"] for row in result["results"]], ["startup", "tick"])
    self.assertEqual(result["results"][0]["data"], result["results"][1]["data"])
    (self.repo / "output.json").write_text(json.dumps(result))
    self.run_tool("preview", "dashboard", "--data", "output.json")
    svg = ET.parse(self.repo / "previews/Galaxy.svg")
    self.assertEqual(len(svg.findall(".//{*}polyline")), 1)
    self.assertIn("<test>", [node.text for node in svg.findall(".//{*}text")])
    self.assertFalse(svg.findall(".//{*}test"))

  def test_replay_preserves_earlier_values(self):
    service = self.repo / "modules/dashboard/files/extension/service.py"
    service.write_text('def handle(event, data, context):\n  context.state["value"] = event\n  return context.state\n')
    (self.repo / "events.jsonl").write_text('{"event":"startup"}\n{"event":"tick"}\n')
    result = self.run_tool("replay", "dashboard", "--allow-code", "--events", "events.jsonl")
    self.assertEqual([row["data"]["value"] for row in result["results"]], ["startup", "tick"])
