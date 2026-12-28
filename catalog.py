"""Regenerate zerog.json after editing module.json or any package file."""
import hashlib
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent
index = {"format": 1, "name": "Firestar’s Workshop", "modules": []}
for manifest in sorted(root.glob("modules/*/module.json")):
  item = json.loads(manifest.read_text())
  if manifest.parent.name != item["id"]:
    raise ValueError(f"Folder and ID must match for {manifest}")
  tested = item.get("testedOn", [])
  if (type(tested) is not list or len(tested) > 32 or
      not all(isinstance(v, str) and len(v) <= 24 and re.fullmatch(r"[1-9][0-9]*[.][0-9]+[.][0-9]+", v) for v in tested) or
      len(set(tested)) != len(tested)):
    raise ValueError(f"Expected unique StarPilot release numbers in testedOn in {manifest}")
  if "requiredProvider" in item:
    if item["requiredProvider"] != "konik":
      raise ValueError(f"Unsupported cloud provider requirement in {manifest}")
    index["format"] = max(2, index["format"])
  if "port" in item:
    port = item["port"]
    if (item.get("experimental") is not True or item.get("deleted") or
        not re.fullmatch("[a-f0-9]{40}", item.get("base", "")) or not isinstance(port, dict) or
        set(port) != {"platforms", "dashcam", "firmware"} or type(port["dashcam"]) is not bool or
        not isinstance(port["platforms"], list) or not 1 <= len(port["platforms"]) <= 64 or
        not all(isinstance(v, str) and re.fullmatch("[A-Z0-9_]{1,96}", v) for v in port["platforms"]) or
        len(set(port["platforms"])) != len(port["platforms"]) or
        not isinstance(port["firmware"], dict) or len(port["firmware"]) > 6 or
        not all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in port["firmware"].values())):
      raise ValueError(f"Invalid experimental vehicle port in {manifest}")
    index["format"] = 3
  files = manifest.parent / "files"
  item["files"] = []
  for path in sorted(files.rglob("*")):
    if path.is_symlink():
      raise ValueError(f"Symlinks are unsupported: {path}")
    if path.is_file():
      data = path.read_bytes()
      item["files"].append({"path": path.relative_to(files).as_posix(), "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
  index["modules"].append(item)
(root / "zerog.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")
