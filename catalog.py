"""Regenerate zerog.json after editing module.json or any package file."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
index = {"format": 1, "name": "Firestar’s Workshop", "modules": []}
for manifest in sorted(root.glob("modules/*/module.json")):
  item = json.loads(manifest.read_text())
  if manifest.parent.name != item["id"]:
    raise ValueError(f"Folder and ID must match for {manifest}")
  if "requiredProvider" in item:
    if item["requiredProvider"] != "konik":
      raise ValueError(f"Unsupported cloud provider requirement in {manifest}")
    index["format"] = 2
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
