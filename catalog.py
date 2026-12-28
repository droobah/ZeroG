"""Regenerate zerog.json after editing module.json or any package file."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path


def check_catalog(checkout, index):
  from graphlib import CycleError, TopologicalSorter

  checkout = checkout.resolve()
  sys.path.insert(0, str(checkout))
  from openpilot.starpilot.galaxy import zerog as zg
  from openpilot.starpilot.galaxy import zerog_source as src
  if not all(Path(module.__file__).resolve().is_relative_to(checkout) for module in (zg, src)):
    raise ValueError("Use a StarPilot checkout with ZeroG support")

  source = dict(host="github", project="local", commit="0" * 40, branch="main")
  prefix = zg.raw_url(source, "")

  def get(link, size):
    if not link.startswith(prefix):
      raise ValueError("Unexpected file location")
    data = (root / link[len(prefix):]).read_bytes()
    if len(data) != size:
      raise ValueError("File changed during validation")
    return data

  catalog = zg.read_catalog(source, index, get)
  if len(zg.encode(catalog)) > 512 * 1024:
    raise ValueError("Catalog is too large after adding previews")
  packages = {p["id"]: dict(p, source="local", enabled=True) for p in catalog["packages"]}
  try:
    TopologicalSorter({name: p.get("depends", {}) for name, p in packages.items()}).prepare()
  except CycleError as exc:
    raise ValueError("Circular dependency: " + " → ".join(exc.args[1])) from exc
  for package in packages.values():
    package["assets"] = {f["path"]: {} for f in package["files"] if f["path"] in zg.LIMITS}
  with tempfile.TemporaryDirectory() as temp:
    for name, item in packages.items():
      try:
        # Only require packages that a fresh install of this module actually needs.
        group = {}
        pending = [name]
        while pending:
          key = pending.pop()
          if key in packages and key not in group:
            group[key] = packages[key]
            pending.extend(group[key].get("depends", {}))
        zg.resolve(list(group.values()))
        if sum(p["kind"] == "Port" for p in group.values()) > 1:
          raise ValueError("Combine native ports into one package")
        if item["kind"] == "Port":
          if item["base"] != src.revision(checkout, "HEAD"):
            raise ValueError("Rebuild this port for the target StarPilot commit")
          zg.check_inputs(item)
          limit = zg.native.MAX_SYSTEM_SOURCE if item.get("port", {}).get("system") else zg.native.MAX_SOURCE
          if item["size"] > limit:
            raise ValueError("Port is too large")
        for f in item["files"]:
          path = f["path"]
          if path.startswith("pictures/"):
            continue
          raw = get(prefix + "modules/" + name + "/files/" + path, f["size"])
          if zg.digest(raw) != f["sha256"]:
            raise ValueError(f"{path} changed during validation")
          if item["kind"] == "Port":
            getattr(src, "validate_payload", src.validate_text)(path, raw)
            if src.git(checkout, "ls-tree", "HEAD", "--", path) and path not in item["requires"]:
              raise ValueError(f"Missing replacement pin for {path}")
            if item.get("port", {}).get("system"):
              from openpilot.starpilot.software import zerog_system
              if path == "opendbc_repo/opendbc/car/car.capnp" and hasattr(src, "registry"):
                src.registry.number(item["port"].get("safetyMode"), src.git(checkout, "show", "HEAD:" + path), raw)
              if path in (src.BOARD_MAIN, zerog_system.MANAGER):
                zerog_system.check_replacement(path, src.git(checkout, "show", "HEAD:" + path), raw)
            elif path == src.BOARD_MAIN:
              src.check_board_startup(src.git(checkout, "show", "HEAD:" + path), raw)
          elif item["kind"] == "Source":
            if path.endswith((".py", ".toml", ".csv", ".json")):
              src.validate_text(path, raw)
          else:
            zg.validate_asset(path, raw, Path(temp), lambda: True)
      except Exception as e:
        raise ValueError(f"{name}: {e}") from e
      print(f"{name} {item['version']} passed local checks")


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--starpilot", type=Path, help="Check against a trusted local StarPilot checkout before writing the catalog")
args = parser.parse_args()
root = Path(__file__).resolve().parent
if (root / "modules").is_symlink():
  raise ValueError("The modules directory cannot be a symlink")
index = {"format": 1, "name": "Firestar’s Workshop", "modules": []}
for manifest in sorted(root.glob("modules/*/module.json")):
  files = manifest.parent / "files"
  if files.is_symlink() or manifest.is_symlink() or manifest.parent.is_symlink():
    raise ValueError(f"Symlinks are unsupported in {manifest}")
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
    system = isinstance(port, dict) and port.get("system") is True
    fields = {"platforms", "dashcam", "firmware"} | ({"system"} if system else set())
    if system and "safetyMode" in port:
      fields.add("safetyMode")
      mode = port["safetyMode"]
      if (not isinstance(mode, str) or len(mode) > 48 or not re.fullmatch("[a-z][a-z0-9]*(?:_[a-z][a-z0-9]*)*", mode) or
          not port.get("firmware")):
        raise ValueError(f"Invalid new safety mode in {manifest}")
      index["format"] = 6
    if (item.get("experimental") is not True or item.get("deleted") or
        not re.fullmatch("[a-f0-9]{40}", item.get("base", "")) or not isinstance(port, dict) or
        set(port) != fields or type(port["dashcam"]) is not bool or
        not isinstance(port["platforms"], list) or len(port["platforms"]) > 64 or
        (not port["platforms"] and (not system or port["dashcam"] or port["firmware"])) or
        not all(isinstance(v, str) and re.fullmatch("[A-Z0-9_]{1,96}", v) for v in port["platforms"]) or
        len(set(port["platforms"])) != len(port["platforms"]) or
        not isinstance(port["firmware"], dict) or len(port["firmware"]) > 6 or
        not all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in port["firmware"].values())):
      raise ValueError(f"Invalid experimental vehicle port in {manifest}")
    index["format"] = max(5 if system else 3, index["format"])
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
    index["format"] = max(4, index["format"])
    depends, conflicts = item.get("depends", {}), item.get("conflicts", [])
    if (type(depends) is not dict or type(conflicts) is not list or len(depends) + len(conflicts) > 24 or
        any(type(k) is not str or not re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}", k) or k == item["id"] for k in [*depends, *conflicts]) or
        any(type(v) is not str or len(v) > 48 or not re.fullmatch("[0-9]+[.][0-9]+[.][0-9]+(?:-[A-Za-z0-9.-]+)?", v) for v in depends.values()) or
        len(set(conflicts)) != len(conflicts) or depends.keys() & set(conflicts)):
      raise ValueError(f"Invalid package dependencies or conflicts in {manifest}")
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
raw = (json.dumps(index, indent=2, ensure_ascii=False) + "\n").encode()
if not 1 <= len(index["modules"]) <= 64 or len(raw) > 256 * 1024:
  parser.error("Keep the catalog between 1 and 64 modules and at most 256 KiB")
if args.starpilot:
  try:
    check_catalog(args.starpilot, index)
  except Exception as e:
    parser.error(str(e))
with tempfile.TemporaryDirectory(dir=root) as tmp:
  temp = Path(tmp) / "zerog.json"
  with temp.open("wb") as output:
    output.write(raw)
    output.flush()
    os.fsync(output.fileno())
  temp.replace(root / "zerog.json")
