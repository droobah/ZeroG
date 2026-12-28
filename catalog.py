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
    index["format"] = max(3, index["format"])
  if "starboard" in item:
    board = item["starboard"]
    if (type(board) is not dict or set(board) != {"version", "styles"} or type(board["version"]) is not int or board["version"] != 1 or
        type(board["styles"]) is not list or not 1 <= len(board["styles"]) <= 12 or
        len(json.dumps(board, separators=(",", ":")).encode()) > 32768):
      raise ValueError(f"Invalid StarBoard version, style count or size in {manifest}")
    names = {"Leave unchanged", "Match style"}
    for style in board["styles"]:
      if (type(style) is not dict or not style.keys() <= {"name", "palette", "roadColors", "widgetColors"} or
          type(style.get("name")) is not str or style["name"] in names or not 1 <= len(style["name"]) <= 32 or
          style["name"] != style["name"].strip() or not style["name"].isprintable() or type(style.get("palette")) is not dict or
          set(style["palette"]) != {"cardFill", "cardBorder", "text"} or
          any(type(v) is not str or not re.fullmatch("#[0-9A-Fa-f]{8}", v) for v in style["palette"].values())):
        raise ValueError(f"Invalid StarBoard name, fields or palette in {manifest}")
      names.add(style["name"])
    first = {k: v for k, v in board["styles"][0].items() if k != "name"}
    theme = manifest.parent / "files/theme.json"
    if theme.is_symlink() or not theme.is_file() or json.loads(theme.read_bytes()) != first:
      raise ValueError(f"Match files/theme.json to the first StarBoard style without its name in {manifest}")
  if "depends" in item or "conflicts" in item:
    index["format"] = 4
    depends, conflicts = item.get("depends", {}), item.get("conflicts", [])
    if (type(depends) is not dict or type(conflicts) is not list or len(depends) + len(conflicts) > 24 or
        any(type(k) is not str or not re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}", k) or k == item["id"] for k in [*depends, *conflicts]) or
        any(type(v) is not str or len(v) > 48 or not re.fullmatch("[0-9]+[.][0-9]+[.][0-9]+(?:-[A-Za-z0-9.-]+)?", v) for v in depends.values()) or
        len(set(conflicts)) != len(conflicts) or depends.keys() & set(conflicts)):
      raise ValueError(f"Invalid package dependencies or conflicts in {manifest}")
  files = manifest.parent / "files"
  if files.is_symlink() or manifest.is_symlink() or manifest.parent.is_symlink():
    raise ValueError(f"Symlinks are unsupported in {manifest}")
  item["files"] = []
  for path in sorted(files.rglob("*")):
    if path.is_symlink():
      raise ValueError(f"Symlinks are unsupported: {path}")
    if path.is_file():
      data = path.read_bytes()
      item["files"].append({"path": path.relative_to(files).as_posix(), "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
  if "starboard" in item and {f["path"] for f in item["files"] if not f["path"].startswith("pictures/")} != {"theme.json"}:
    raise ValueError(f"Keep only theme.json and optional pictures with a StarBoard theme in {manifest}")
  index["modules"].append(item)
(root / "zerog.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")
