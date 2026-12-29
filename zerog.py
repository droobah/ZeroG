#!/usr/bin/env python3
"""ZeroG developer tools. Run from your copy of the example repo with Python 3.11 or newer."""
import argparse
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "catalog.py"
KINDS = ("widget", "dashboard", "service", "library", "hook", "controller", "planner", "starport", "theme", "models", "radar", "system")
TARGETS = {"controller": "lateral.controller", "planner": "planner.longitudinal", "starport": "starport.distance"}
SERVICE = '''def handle(event, data, context):
  if event == "action":
    context.state.clear()
  count = context.state.get("count", 0) + int(event == "tick")
  context.state["count"] = count
  return {"value": count, "history": list(range(max(0, count - 15), count + 1))}
'''
HOOK = '''def apply(next_call, settings, *args, **kwargs):
  return next_call(*args, **kwargs)
'''
RADAR = '''class Radar:
  def __init__(self, platform, settings):
    self.platform = platform
    self.settings = settings

  def update(self, packets, speed):
    # No complete scan yet. Never report an empty road without a verified scan.
    return None
'''
UPLOAD = """set -eu
parked() {
  test "$(cat /data/params/d/IsOffroad)" = 1 && test "$(cat /data/params/d/IsEngaged)" = 0
}
parked
umask 077
dir=/data/starpilot/zerog
mkdir -p "$dir"
file=$(mktemp "$dir/.upload.XXXXXX")
trap 'rm -f "$file"' EXIT
cat > "$file"
test "$(sha256sum "$file" | cut -d' ' -f1)" = EXPECTED_DIGEST
parked
mv "$file" "$dir/inbox.zip"
"""


def require(condition, why):
  if not condition:
    raise ValueError(why)


def dumps(data):
  return json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def folder(key):
  require(re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,79}", key), "Use a short module ID with letters, numbers, underscores or dashes")
  dest = ROOT / "modules" / key
  require(not dest.parent.is_symlink() and not dest.is_symlink(), "Refusing a linked module directory")
  return dest


def scaffold(args):
  key, kind = args.id, args.kind
  dest = folder(key)
  require(not dest.exists(), f"{dest} already exists")
  if kind == "system":
    require(args.source, "Supply --from FEATURE_REF. Add --platform for vehicle changes.")
    flags = [flag for platform in args.platform for flag in ("--platform", platform)]
    run_catalog(args.starpilot, "--system", key, "--from", args.source, *flags, *(["--dashcam"] if args.dashcam else []))
    return {"created": str(dest)}
  title = args.name or key.replace("-", " ").replace("_", " ").title()
  item = {"id": key, "name": title, "version": "0.1.0", "author": args.author, "description": title, "experimental": True}
  files = {}
  if kind == "theme":
    style = {"palette": {"text": "#FFFFFFFF", "cardFill": "#191631E6", "cardBorder": "#BB95FFFF"}}
    item.update(starboard={"version": 1, "styles": [dict(style, name=title[:32])]}, experimental=False)
    files["theme.json"] = dumps(style)
  elif kind == "models":
    require(args.repository, "Specify --repository with a model repository URL")
    files["models.json"] = dumps({"repository": args.repository})
  elif kind == "radar":
    require(args.platform, "Specify the real --platform for this decoder")
    item["port"] = {"platforms": args.platform, "radar": 1, "dashcam": args.dashcam, "firmware": {}}
    files["radar.py"] = RADAR
  else:
    ext = item["extension"] = {"version": 1, "access": []}
    if kind == "library":
      ext.update(access=["python"], exports=["transform"])
      files["extension/library.py"] = "def transform(value):\n  return value\n"
    else:
      item["settings"] = [{"id": "active", "type": "toggle", "label": "Enable " + title[:32], "default": True}]
      if kind in TARGETS or kind == "hook":
        target = args.target or TARGETS.get(kind)
        require(target, "Choose --target using the api command")
        ext.update(access=["python"] + ([] if target.startswith(("starport.", "home.")) else ["driving"]),
                   bindings={target: {"handler": "apply", "when": "active"}})
        files["extension/hooks.py"] = ("async " + HOOK.replace("return next_call", "return await next_call")
                                       if target.endswith("@async") else HOOK)
      elif kind == "widget":
        ext.update(access=["display"], views=[
          {"id": "tile", "surface": "home", "title": title, "text": "Tap to open", "animation": "orbit", "open": "details", "when": "active"},
          {"id": "details", "surface": "galaxy", "title": title, "text": "Ready", "when": "active"}])
        files["extension/content.json"] = "{}\n"
      else:
        events = ["startup", "tick"]
        ext.update(access=["python"], service={"events": events, "mode": "parked", "period": 5, "when": "active"})
        files["extension/service.py"] = SERVICE
        if kind == "dashboard":
          ext["access"].extend(["display", "actions"])
          events.append("action")
          ext["views"] = [{"id": "summary", "surface": "galaxy.home", "title": title, "key": "value", "chart": "history", "open": "detail", "when": "active"},
                          {"id": "detail", "surface": "galaxy.home", "title": title, "page": "detail", "key": "value", "action": "reset", "when": "active"}]
  dest.parent.mkdir(exist_ok=True)
  with tempfile.TemporaryDirectory(dir=ROOT) as temp:
    draft = Path(temp) / key
    for path, code in files.items():
      p = draft / "files" / path
      p.parent.mkdir(parents=True, exist_ok=True)
      p.write_text(code)
    (draft / "module.json").write_text(dumps(item))
    draft.rename(dest)
  return {"created": str(dest), "files": list(files), "next": "Edit module.json and the generated files, then run test."}


def run_catalog(checkout, *flags):
  result = subprocess.run([sys.executable, "-B", CATALOG, "--starpilot", checkout, *flags], cwd=ROOT,
                          capture_output=True, timeout=180)
  require(result.returncode == 0, result.stderr.decode(errors="replace").strip().split("error: ")[-1][-2000:])
  return result


def diagnose(checkouts):
  reports = []
  for checkout in checkouts:
    report = {"release": str(checkout)}
    try:
      result = run_catalog(checkout, "--emit")
      catalog = json.loads(result.stdout)
      report.update(ok=True, format=catalog["format"], packages=[p["id"] for p in catalog["modules"]],
                    notes=result.stderr.decode().splitlines(), current=(ROOT / "zerog.json").exists()
                    and (ROOT / "zerog.json").read_bytes() == result.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
      report.update(ok=False, error=str(error), help="Check the named release API, target and payload. Keep required checks enabled.")
    reports.append(report)
  return {"ok": all(r["ok"] for r in reports), "results": reports}


def bundle(checkout):
  raw = run_catalog(checkout, "--emit").stdout
  contents = io.BytesIO()
  with zipfile.ZipFile(contents, "w") as archive:
    archive.writestr(zipfile.ZipInfo("zerog.json"), raw)
    for item in json.loads(raw)["modules"]:
      for f in item["files"]:
        file = folder(item["id"]) / "files" / f["path"]
        require(file.resolve().is_relative_to(ROOT) and file.stat().st_size <= 40 * 1024**2, "Unexpected upload file")
        data = file.read_bytes()
        require(hashlib.sha256(data).hexdigest() == f["sha256"], "Files changed while building. Retry.")
        archive.writestr(zipfile.ZipInfo(file.relative_to(ROOT).as_posix()), data)
        require(contents.tell() <= 40 * 1024**2 and len(archive.filelist) <= 512, "Use a smaller development catalog")
  require(contents.tell() <= 40 * 1024**2, "Development catalog exceeds 40 MiB")
  return contents.getvalue()


def sdk(checkout):
  sys.path.insert(0, str(checkout))
  from openpilot.starpilot.software import zerog_extensions as ext, zerog_hooks as hooks
  require(all(Path(m.__file__).resolve().is_relative_to(checkout) for m in (ext, hooks)), "Use a trusted StarPilot checkout")
  return ext, hooks


def api(checkout, query=""):
  ext, hooks = sdk(checkout)
  contract = json.loads((checkout / "openpilot/starpilot/zerog_api.json").read_bytes())
  if not query:
    return {"versions": contract, "fields": sorted(ext.ROOT_KEYS), "access": ext.ACCESS, "events": ext.EVENTS, "streams": ext.STREAMS,
                "surfaces": ext.SURFACES, "bindings": ext.BINDINGS, "templates": KINDS}
  query = query.casefold()
  matches = []
  aliases = {value: key for key, value in ext.BINDINGS.items()}
  for root in ("openpilot", "opendbc_repo/opendbc/car"):
    for file in sorted((checkout / root).rglob("*.py")):
      if file.is_symlink() or file.stat().st_size > 2_000_000:
        continue
      module = ".".join(file.relative_to(checkout).with_suffix("").parts).removeprefix("opendbc_repo.")
      try:
        hooks.source_path(module + ":check")
        code = file.read_bytes()
        if query not in module.casefold() and query.encode() not in code.lower() and not any(
            query in k and v.startswith(module + ":") for k, v in ext.BINDINGS.items()):
          continue
        tree = ast.parse(code)
      except (OSError, SyntaxError, ValueError):
        continue
      for owner in [tree, *(n for n in tree.body if isinstance(n, ast.ClassDef))]:
        for node in owner.body:
          if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
          attr = ("" if owner is tree else owner.name + ".") + node.name
          kind = "async" if isinstance(node, ast.AsyncFunctionDef) else ""
          if any(isinstance(d, ast.Name) and d.id == "property" for d in node.decorator_list):
            kind = "get"
          if any(isinstance(d, ast.Attribute) and d.attr == "setter" for d in node.decorator_list):
            kind = "set"
          target = module + ":" + attr + ("@" + kind if kind else "")
          alias = aliases.get(target)
          if query not in target.casefold() and query not in (alias or ""):
            continue
          try:
            hooks.source_path(target)
            hooks.definition(code, attr, target, kind)
          except ValueError:
            continue
          matches.append({"target": target, "alias": alias, "line": node.lineno, "signature": ast.unparse(node.args)})
          if len(matches) == 50:
            return {"targets": matches, "truncated": True}
  return {"targets": matches, "truncated": False}


def settings_for(item, path):
  from openpilot.starpilot.galaxy import zerog
  rows = zerog.settings_schema(item.get("settings", []))
  values = {row["id"]: row["default"] for row in rows}
  if path:
    selected = json.loads(path.read_bytes())
    require(isinstance(selected, dict), "Use a JSON object keyed by setting ID")
    for key, value in selected.items():
      row = next((r for r in rows if r["id"] == key), None)
      require(row is not None and zerog.valid_setting(row, value), f"Unknown setting or invalid value for {key}")
    values.update(selected)
  return values


def simulate(args, catalog):
  """Explicit, local execution in a disposable process. Never run code you haven't reviewed."""
  import asyncio
  import copy
  import shutil
  ext, hooks = sdk(args.starpilot)
  from openpilot.starpilot.software import zerog_services as services
  from openpilot.starpilot.galaxy import zerog
  entry = next(m for m in catalog["modules"] if m["id"] == args.id)
  item = zerog.package({"host": "github", "project": "local", "branch": "main", "commit": "0" * 40}, entry)
  item.update(source="local", settingValues=settings_for(item, args.settings))
  spec = ext.spec(item)
  component = hooks.options(spec.get("bindings", {}).get(args.binding)) if args.binding else spec.get("service")
  require(component, "Choose a declared --binding or a module with a service")
  if not ext.enabled(component, item["settingValues"]):
    return {"skipped": "Disabled by " + component["when"], "results": []}
  require(not spec.get("imports"), "Replay cross-source dependencies on a dedicated bench with those versions installed")
  with tempfile.TemporaryDirectory() as temp:
    base = Path(temp)
    dest = base / ext.location(item["manifest"])
    shutil.copytree(folder(args.id) / "files/extension", dest)
    context = services.Context(base, base, item, [item])
    if args.binding:
      callback = getattr(ext.code_module(base, item, [item], "hooks"), component["handler"])
    else:
      callback = ext.code_module(base, item, [item], "service").handle
    if args.events:
      require(args.events.stat().st_size <= 4 * 1024**2, "Use up to 4 MiB of JSON lines")
      rows = [json.loads(line) for line in args.events.read_text().splitlines() if line.strip()]
    else:
      require(not args.binding, "Pass --events with args, kwargs and stock for each sample")
      rows = [{"event": name, "data": {"time": 1.0} if name == "tick" else {}} for name in ("startup", "tick")
              if name in spec["service"]["events"]]
    require(0 < len(rows) <= 10000, "Supply 1 to 10000 events with --events")
    last = {}

    def record(row):
      nonlocal last
      if not args.binding:
        require(row["event"] in spec["service"]["events"], "Undeclared event")
        value = callback(row["event"], row.get("data", {}), context)
        if value is not None:
          last = copy.deepcopy(services.output(value))
        return {"event": row["event"], "data": last}
      async def async_next(*a, **kw):
        return row["stock"]
      call = async_next if args.binding.endswith("@async") else lambda *a, **kw: row["stock"]
      result = callback(call, context.settings, *row.get("args", []), **row.get("kwargs", {}))
      if asyncio.iscoroutine(result):
        result = asyncio.run(result)
      return {"stock": row["stock"], "result": result, "changed": result != row["stock"]}
    return {"results": [record(row) for row in rows]}


def preview(args):
  import html
  ext_api, _ = sdk(args.starpilot)
  from openpilot.starpilot.software.zerog_views import layout
  from openpilot.starpilot.software.zerog_services import output
  def render():
    item = json.loads((folder(args.id) / "module.json").read_bytes())
    ext = item.get("extension", item.get("port", {}).get("extension", {}))
    settings = settings_for(item, args.settings)
    values = json.loads(args.data.read_bytes()) if args.data else {}
    require(isinstance(values, dict), "Use a JSON object or the result of a service replay")
    samples = values.get("results")
    if isinstance(samples, list) and samples and isinstance(samples[-1], dict):
      require("event" in samples[-1], "Use a service replay for --data")
      values = samples[-1]["data"]
    values = output(values)
    result = {}
    for device, width, height in (("C3", 2160, 1080), ("C3X", 2160, 1080), ("C4", 536, 240), ("Galaxy", 390, 844)):
      offsets = {}
      body = []
      top = 18
      for view in ext.get("views", []):
        if not ext_api.enabled(view, settings):
          continue
        surface = view["surface"]
        if surface.startswith("galaxy") != (device == "Galaxy"):
          continue
        side = view.get("position", "left")
        pos = (surface, side) if device != "Galaxy" else "phone"
        index = offsets.get(pos, 0)
        offsets[pos] = index + 1
        if device == "Galaxy":
          chart = values.get(view.get("chart"))
          plot = isinstance(chart, list) and len(chart) > 1
          link = "Opens " + view["open"] if view.get("open") else ""
          action = "Action · " + view["action"].replace("_", " ") if view.get("action") else ""
          caption = "    /    ".join(s for s in (link, action) if s)
          label = view["id"] + "  ·  " + ("Detail page" if view.get("page") else surface)
          x, y, w = 16, top, width - 32
          h = 118 + (76 if plot else 0) + (28 if caption else 0)
          top += h + 16
          height = max(height, top)
        else:
          if height <= 300 and surface == "home" and any(v > 0 for k, v in offsets.items() if k != pos and k[0] == "home"):
            continue
          if height <= 300 and surface == "home" and index:
            continue
          x, y, w, h = layout(width, height, side, index, surface == "road")
        color = view.get("accent", "#AB82FF")
        require(re.fullmatch(r"#[a-fA-F0-9]{6}", color), "Invalid accent")
        title = html.escape(view["title"][:24])
        raw = values.get(view["key"], "—") if view.get("key") else view.get("text", "")
        value = html.escape((str(raw) + view.get("unit", ""))[:24])
        if device == "Galaxy":
          body.extend([f'<svg x="{x}" y="{y}" width="{w}" height="{h}" fill="#FAF7FF">',
                       f'<rect width="{w}" height="{h}" rx="22" fill="#19182C" stroke="#39364F"/>',
                       f'<text x="21" y="30" font-size="14" fill="{color}">{html.escape(label[:40])}</text>',
                       f'<text x="21" y="60" font-weight="bold" font-size="20">{title}</text>',
                       f'<text x="21" y="98" font-size="24">{value}</text>'])
          if plot:
            lo, span = min(chart), max(chart) - min(chart) or 1
            points = " ".join(f"{21 + n * (w-42) / (len(chart)-1):.1f},{171 - 54 * (v-lo)/span:.1f}" for n, v in enumerate(chart))
            body.append(f'<polyline points="{points}" stroke="{color}" fill="none" stroke-width="3"/>')
          if caption:
            body.append(f'<text x="21" y="{h-19}" font-size="15" fill="{color}">{html.escape(caption[:38])}</text>')
          body.append("</svg>")
          continue
        size = min(26, int(h * .30))
        body.extend([f'<svg x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}">',
                     f'<rect width="{w}" height="{h}" rx="{h//5}" fill="#19182C"/>',
                     f'<circle cx="{h//2}" cy="{h//2}" r="{h//7}"/>',
                     f'<text x="{h}" y="{h*.42}" font-size="{size}">{title}</text>',
                     f'<text x="{h}" y="{h*.83}" font-size="{size}" fill="white">{value}</text></svg>'])
      if body:
        result[device] = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" font-family="sans-serif">' +
                          '<rect width="100%" height="100%" fill="#090914"/>' + "".join(body) + "</svg>")
    require(result, "No enabled views to preview with these settings")
    return result
  frames = render()
  if not args.live:
    args.output.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, svg in frames.items():
      file = args.output / (name + ".svg")
      require(not file.is_symlink(), "Refusing a linked preview file")
      file.write_text(svg)
      paths.append(str(file))
    return {"previews": paths}
  from http.server import BaseHTTPRequestHandler, HTTPServer
  class Preview(BaseHTTPRequestHandler):
    def do_GET(self):
      if self.path != "/" or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
        self.send_error(404)
        return
      try:
        panels = "".join(f"<h2>{name}</h2>{svg}" for name, svg in render().items())
      except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        panels = "<p>" + html.escape(str(error)) + "</p>"
      body = ('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="2">' +
              '<meta name="viewport" content="width=device-width, initial-scale=1"><title>ZeroG preview</title>' +
              '<style>body{background:#090914;color:#FAF7FF;font:16px system-ui;margin:0 auto;max-width:1040px;padding:20px}' +
              'h1{font-size:24px}h2{color:#C2A0FF;font-size:17px}body>svg{display:block;max-width:100%;max-height:78vh;margin:auto}</style>' +
              '<h1>ZeroG preview</h1>' + panels)
      self.send_response(200)
      self.send_header("Content-Type", "text/html; charset=utf-8")
      self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
      self.end_headers()
      self.wfile.write(body.encode())
  with HTTPServer(("127.0.0.1", 0), Preview) as server:
    print(f"http://127.0.0.1:{server.server_port}/", flush=True)
    server.serve_forever()


def mcp(checkout):
  """Read-only stdio tools. The caller fixes the checkout before startup."""
  tools = [{"name": name, "description": desc, "annotations": {"readOnlyHint": True},
            "inputSchema": {"type": "object", "properties": props, "additionalProperties": False}}
           for name, desc, props in (
             ("api", "List ZeroG capabilities or search supported Python targets", {"query": {"type": "string", "maxLength": 120}}),
             ("validate", "Check the local catalog and packages without executing package code", {}),
             ("templates", "List available starter types", {}))]
  for line in sys.stdin:
    request = {}
    try:
      request = json.loads(line)
      require(isinstance(request, dict) and request.get("jsonrpc") == "2.0", "Invalid request")
      method = request.get("method")
      if "id" not in request:
        continue
      if method == "initialize":
        result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "zerog", "version": "1.0.0"}}
      elif method == "ping":
        result = {}
      elif method == "tools/list":
        result = {"tools": tools}
      elif method == "tools/call":
        params = request["params"]
        name = params["name"]
        args = params.get("arguments", {})
        require(name in ("api", "validate", "templates") and type(args) is dict and
                set(args) <= ({"query"} if name == "api" else set()), "Invalid tool or arguments")
        query = args.get("query", "")
        require(isinstance(query, str) and len(query) <= 120, "Invalid query")
        data = api(checkout, query) if name == "api" else diagnose([checkout]) if name == "validate" else {"templates": KINDS}
        result = {"content": [{"type": "text", "text": dumps(data)}], "isError": data.get("ok") is False}
      else:
        print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "error": {"code": -32601, "message": "Method not found"}}), flush=True)
        continue
      response = {"result": result}
    except (KeyError, ValueError, TypeError, AttributeError, OSError, ImportError) as error:
      response = {"error": {"code": -32602, "message": str(error)}}
    print(json.dumps({"jsonrpc": "2.0", "id": request.get("id") if isinstance(request, dict) else None, **response}), flush=True)


def publish(args):
  def git(*flags):
    return subprocess.check_output(["git", "--no-optional-locks", "-c", "gc.auto=0", "-c", "maintenance.auto=false", *flags],
                                   cwd=ROOT, text=True).strip()
  require(Path(git("rev-parse", "--show-toplevel")).resolve() == ROOT, "Use the package repository root")
  require(not git("status", "--porcelain"), "Commit the reviewed files and catalog first")
  raw = run_catalog(args.starpilot, "--emit").stdout
  require(raw == (ROOT / "zerog.json").read_bytes(), "Regenerate and commit zerog.json first")
  git("ls-files", "--error-unmatch", "zerog.json", *(f'modules/{m["id"]}/files/{f["path"]}'
                                                     for m in json.loads(raw)["modules"] for f in m["files"]))
  branch = git("symbolic-ref", "--short", "HEAD")
  require(git("rev-parse", "--abbrev-ref", "@{upstream}") == "origin/" + branch, "Use an existing same-name origin branch")
  remote = git("ls-remote", "--exit-code", "origin", "refs/heads/" + branch).split()[0]
  git("merge-base", "--is-ancestor", remote, "HEAD")
  head = git("rev-parse", "HEAD")
  if args.push:
    git("push", "origin", head + ":refs/heads/" + branch)
    require(git("ls-remote", "--exit-code", "origin", "refs/heads/" + branch).split()[0] == head, "Verify the remote revision")
  return {"branch": branch, "commit": head, "pushed": args.push}


def main():
  parser = argparse.ArgumentParser(description=__doc__)
  sub = parser.add_subparsers(required=True, dest="command")
  for cmd in ("create", "api", "test", "preview", "simulate", "replay", "install", "publish", "mcp"):
    p = sub.add_parser(cmd)
    p.add_argument("--starpilot", type=Path, default=os.environ.get("STARPILOT"), help="Path to a trusted StarPilot release")
    if cmd in ("create", "preview", "simulate", "replay"):
      p.add_argument("id")
    if cmd == "create":
      p.add_argument("--kind", choices=KINDS, default="widget")
      p.add_argument("--name")
      p.add_argument("--author", default="Developer")
      p.add_argument("--target")
      p.add_argument("--repository")
      p.add_argument("--from", dest="source")
      p.add_argument("--platform", action="append", default=[])
      p.add_argument("--dashcam", action="store_true")
    if cmd == "test":
      p.add_argument("--against", type=Path, action="append", default=[], help="Additional trusted release checkout. Repeat as needed.")
    if cmd == "api":
      p.add_argument("--search", default="")
    if cmd in ("preview", "simulate", "replay"):
      p.add_argument("--settings", type=Path, help="JSON setting IDs and values to try instead of their defaults")
    if cmd == "preview":
      p.add_argument("--output", type=Path, default=Path("previews"))
      p.add_argument("--data", type=Path)
      p.add_argument("--live", action="store_true")
    if cmd in ("simulate", "replay"):
      p.add_argument("--events", type=Path, required=cmd == "replay")
      p.add_argument("--binding", help="Compare a hook with recorded stock results")
      p.add_argument("--allow-code", action="store_true", help="Run the trusted module locally with your account's privileges")
    if cmd == "install":
      group = p.add_mutually_exclusive_group(required=True)
      group.add_argument("--output", type=Path)
      group.add_argument("--device", help="Already configured SSH host for your parked development device")
    if cmd == "publish":
      p.add_argument("--push", action="store_true", help="Push the reviewed HEAD to its existing upstream branch")
  args = parser.parse_args()
  if args.command != "create" or args.kind == "system":
    require(args.starpilot, "Set STARPILOT or pass --starpilot PATH to a trusted StarPilot checkout")
    args.starpilot = args.starpilot.resolve(strict=True)
  if args.command == "create":
    return scaffold(args)
  if args.command == "test":
    return diagnose([args.starpilot, *(p.resolve() for p in args.against)])
  if args.command == "api":
    return api(args.starpilot, args.search)
  if args.command == "mcp":
    return mcp(args.starpilot)
  if args.command == "preview":
    return preview(args)
  if args.command in ("simulate", "replay"):
    require(args.allow_code, "Review the module first. Local replay runs code with your privileges. Confirm with --allow-code.")
    if os.getenv("ZEROG_REPLAY_CHILD") == "1":
      return simulate(args, json.loads(run_catalog(args.starpilot, "--emit").stdout))
    result = subprocess.run([sys.executable, "-B", *sys.argv], capture_output=True, env=dict(os.environ, ZEROG_REPLAY_CHILD="1"), timeout=30)
    require(result.returncode == 0, result.stderr.decode(errors="replace")[-1200:])
    return json.loads(result.stdout)
  if args.command == "install":
    data = bundle(args.starpilot)
    sha = hashlib.sha256(data).hexdigest()
    if args.output:
      with args.output.open("xb") as stream:
        stream.write(data)
      return {"file": str(args.output), "sha256": sha}
    require(re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.@-]{0,190}", args.device), "Use a configured SSH host")
    subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "--", args.device,
                    UPLOAD.replace("EXPECTED_DIGEST", sha)], input=data, check=True, timeout=90)
    return {"sha256": sha, "next": "Open Galaxy → ZeroG → Sources → Review upload to inspect and install."}
  return publish(args)


if __name__ == "__main__":
  try:
    result = main()
    if result is not None:
      sys.stdout.write(dumps(result))
      sys.exit(int(result.get("ok") is False))
  except (ValueError, TypeError, KeyError, StopIteration, OSError, ImportError, subprocess.SubprocessError) as error:
    sys.stderr.write(dumps({"ok": False, "error": str(error) or "Check your module ID and files"}))
    sys.exit(1)
