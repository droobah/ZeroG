import importlib.util
import json
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
FILES = ROOT / "modules/mr76/files"
DATA = Path(__file__).parent / "data"
MANIFEST = json.loads((FILES.parent / "module.json").read_text())
DEFAULTS = {s["id"]: s["default"] for s in MANIFEST["settings"]}
CAR = MANIFEST["port"]["platforms"][0]

spec = importlib.util.spec_from_file_location("_mr76", FILES / "radar.py", submodule_search_locations=[str(FILES / "radar")])
radar = importlib.util.module_from_spec(spec)
sys.modules["_mr76"] = radar
spec.loader.exec_module(radar)
protocol = sys.modules["_mr76.protocol"]

TICK = 10_000_000  # card runs at 100 Hz
PERSON = {"ID": 5, "DistLong": 30.0, "DistLat": 2.0, "VrelLong": -1.5, "VrelLat": 0.0, "DynProp": 0, "RCS": 10.0}


def frame(base, values, sensor_id=0, bus=1):
  word = 0
  for name, value in values.items():
    lsb, size, factor, offset = protocol.SIGNALS[base][name]
    word |= round((value - offset) / factor) << ((7 - lsb // 8) * 8 + lsb % 8)
  return protocol.address(base, sensor_id), word.to_bytes(8, "big"), bus


def capture(name):
  rows = []
  for line in (DATA / name).read_text().splitlines():
    stamp, addr, data = re.fullmatch(r"\(([\d.]+)\) \S+ ([0-9A-F]+)#([0-9A-F]*)", line).groups()
    rows.append((int(float(stamp) * 1e9), (int(addr, 16), bytes.fromhex(data), 1)))
  return rows


class Sim:
  """100 Hz CAN batches with a 60 ms radar scan, a 1 Hz heartbeat and other car traffic."""

  def __init__(self, fingerprint=None, real_id=None, **settings):
    self.settings = {**DEFAULTS, "mode": "Active", **settings}
    self.radar = radar.Radar(CAR, self.settings, fingerprint or {})
    self.id = self.settings["sensorId"] if real_id is None else real_id
    self.tick = 0
    self.objects = [PERSON]
    self.on = self.heartbeat = True

  def scan(self, objects=None):
    objects = self.objects if objects is None else objects
    return [frame(protocol.OBJ_LIST_STATUS, {"NofObjects": len(objects)}, self.id),
            *(frame(protocol.OBJ_GENERAL, o, self.id) for o in objects)]

  def step(self, extra=()):
    self.tick += 1
    frames = [(0x0C9, bytes(8), 0)]
    if self.on and self.heartbeat and self.tick % 100 == 1:
      frames.append(frame(protocol.RADAR_STATE, {"SensorID": self.id}, self.id))
    if self.on and self.tick % 6 == 0:
      frames += self.scan()
    result = self.radar.update([(self.tick * TICK, [*frames, *extra])], 10.)
    check(result)
    return result

  def run(self, ticks):
    return [r for r in (self.step() for _ in range(ticks)) if r is not None]

  def last(self, ticks=20):
    return self.run(ticks)[-1]


def check(result):
  """The rules ZeroG enforces. Breaking one stops the decoder until restart."""
  if result is None:
    return
  assert result.keys() <= {"status", "reason", "tracks"}
  assert result["status"] in ("searching", "active", "lost", "blocked")
  assert len(result["reason"]) <= 96 and result["reason"].isprintable(), result["reason"]
  assert (result["status"] == "active") == ("tracks" in result)
  rows = result.get("tracks", [])
  assert len(rows) <= 128 and len({r[0] for r in rows}) == len(rows)
  for key, *numbers in rows:
    assert type(key) is int and 0 <= key < 2**32
    assert all(math.isfinite(v) for v in numbers) and numbers[0] >= 0


class Active(unittest.TestCase):
  def test_reports_each_scan_once(self):
    sim = Sim()
    results = [sim.step() for _ in range(120)]
    self.assertEqual([i for i, r in enumerate(results, 1) if r and r["status"] == "active"], list(range(6, 121, 6)))

  def test_position_and_sign(self):
    _, distance, lateral, speed = Sim(longOffsetCm=-100, latOffsetCm=25).last()["tracks"][0]
    # MR76 lateral is positive to the right, StarPilot's to the left.
    self.assertAlmostEqual(distance, 29.0)
    self.assertAlmostEqual(lateral, -1.75)
    self.assertAlmostEqual(speed, -1.5)
    self.assertAlmostEqual(Sim(upsideDown=True).last()["tracks"][0][2], 2.0)

  def test_yaw(self):
    sim = Sim(yawTenths=50)
    sim.objects = [{**PERSON, "DistLong": 20.0, "DistLat": 0.0}]
    _, distance, lateral, _ = sim.last()["tracks"][0]
    self.assertAlmostEqual(distance, 20 * math.cos(math.radians(5)))
    self.assertAlmostEqual(lateral, 20 * math.sin(math.radians(5)))

  def test_filters(self):
    sim = Sim(maxLatCm=300, dropOncoming=True)
    sim.objects = [PERSON, {**PERSON, "ID": 2, "DynProp": 2}, {**PERSON, "ID": 3, "RCS": -5.0}, {**PERSON, "ID": 4, "DistLat": 4.0}]
    result = sim.last()
    self.assertEqual(len(result["tracks"]), 1)
    self.assertEqual(result["reason"], "Using 1 of 4 objects")

  def test_empty_scan_is_active(self):
    sim = Sim()
    sim.objects = []
    self.assertEqual(sim.last()["tracks"], [])
    self.assertEqual(sim.last()["status"], "active")

  def test_track_ids_are_not_reused(self):
    sim = Sim()
    first = sim.last()["tracks"][0][0]
    self.assertEqual(sim.last()["tracks"][0][0], first)
    sim.objects = [{**PERSON, "DistLong": 60.0}]  # same MR76 ID, different object
    self.assertNotEqual(sim.last()["tracks"][0][0], first)

  def test_scan_split_across_batches(self):
    sim = Sim()
    sim.run(20)
    sim.on = False
    parts = sim.scan([{**PERSON, "ID": i} for i in range(4)])
    self.assertIsNone(sim.step(parts[:3]))
    self.assertEqual(len(sim.step(parts[3:])["tracks"]), 4)

  def test_dropped_frames(self):
    sim = Sim()
    sim.run(20)
    sim.on = False
    objects = [{**PERSON, "ID": i} for i in range(4)]
    self.assertIsNone(sim.step(sim.scan(objects)[:-1]))  # an object is missing
    # The next header is missing too, so the same IDs arrive twice.
    self.assertIsNone(sim.step(sim.scan(objects)[1:]))
    self.assertEqual(len(sim.step(sim.scan(objects))["tracks"]), 4)

  def test_lost_radar_is_never_an_empty_scan(self):
    sim = Sim()
    sim.run(30)
    sim.on = False
    results = sim.run(100)
    self.assertEqual({r["status"] for r in results}, {"lost"})
    self.assertIn("Lost 1 time ", results[-1]["reason"])
    # ZeroG replaces our reason if it hears nothing for 200 ms.
    self.assertGreater(len(sim.run(100)), 15)

  def test_recovers_after_steady_data(self):
    sim = Sim()
    sim.run(30)
    sim.on = False
    sim.run(100)
    sim.on = True
    start = sim.tick
    while (result := sim.step()) is None or result["status"] != "active":
      self.assertLess(sim.tick - start, 500)
    self.assertGreaterEqual(sim.tick - start, 200)
    self.assertTrue(result["tracks"])

  def test_missing_heartbeat(self):
    sim = Sim()
    sim.run(30)
    sim.heartbeat = False
    self.assertIn("heartbeat", sim.last(400)["reason"])

  def test_never_found(self):
    sim = Sim()
    sim.on = False
    self.assertEqual(sim.last()["reason"], "Waiting for the radar")
    result = sim.last(1100)
    self.assertEqual(result["status"], "searching")
    self.assertIn("not found", result["reason"])

  def test_wrong_sensor_id_or_bus(self):
    result = Sim(sensorId=2, real_id=0).last(200)
    self.assertEqual((result["status"], result["reason"]), ("blocked", "Radar found at sensor ID 0, not 2"))
    self.assertEqual(Sim(bus="2").last(200)["status"], "searching")

  def test_live_conflicts(self):
    for extra in ((0x200, bytes(6), 1), (0x201, bytes(6), 1), frame(protocol.RADAR_STATE, {"SensorID": 3})):
      sim = Sim()
      sim.run(30)
      sim.step([extra])
      self.assertEqual(sim.last(300)["status"], "blocked")


class Startup(unittest.TestCase):
  def setUp(self):
    raw = json.loads((DATA / "bolt_2020_pedal.json").read_text())["fingerprint"]
    self.bolt = {int(bus): {int(a): n for a, n in ids.items()} for bus, ids in raw.items()}

  def test_bolt(self):
    self.assertEqual(Sim(self.bolt).last()["status"], "active")
    shared = Sim(self.bolt, bus="0").last()  # the comma pedal answers on 0x201
    self.assertEqual(shared["status"], "blocked")
    self.assertIn("0x201", shared["reason"])

  def test_radars_own_frames_are_not_a_conflict(self):
    own = {protocol.address(b, 0): 8 for b in protocol.MR76_ADDRESSES if b != protocol.RADAR_CFG}
    for seen in (own, {0x60A: 8}):
      self.assertEqual(Sim({1: seen}).last()["status"], "active")
    self.assertEqual(Sim({1: {**own, 0x200: 6}}).last()["status"], "blocked")


class Passive(unittest.TestCase):
  def test_is_the_default(self):
    self.assertEqual(DEFAULTS["mode"], "Passive")
    self.assertTrue(radar.Radar(CAR, {}, {}).passive)
    self.assertTrue(radar.Radar(CAR, DEFAULTS, {}).passive)

  def test_never_affects_driving(self):
    def lost(sim):
      sim.run(100)
      sim.on = False

    cases = {
      "Would use 1 of 1 objects": Sim(mode="Passive"),
      "Lost 1 time": Sim(mode="Passive"),
      "not 2": Sim(mode="Passive", sensorId=2, real_id=0),
      "Car uses 0x200": Sim({1: {0x200: 6}}, mode="Passive"),
      "above the maximum": Sim(mode="Passive", rcsMin=40),
    }
    lost(cases["Lost 1 time"])
    for reason, sim in cases.items():
      results = [sim.step() for _ in range(300)]
      reports = [r for r in results if r]
      self.assertTrue(all(r["status"] == "active" and r["tracks"] == [] for r in reports), reason)
      self.assertIn(reason, reports[-1]["reason"])
      self.assertEqual(len(reports), 60)  # 20 Hz, inside StarPilot's 8-24 Hz


class Recorded(unittest.TestCase):
  """Frames from a real MR76 on the bench, firmware 2.0.5."""

  def play(self, name, **settings):
    decoder = radar.Radar(CAR, {**DEFAULTS, "mode": "Active", **settings}, {})
    batches = {}
    for stamp, message in capture(name):
      batches.setdefault(stamp // TICK, []).append(message)
    results = []
    for tick in range(min(batches), max(batches) + 1):
      result = decoder.update([((tick + 1) * TICK, [(0x0C9, bytes(8), 0), *batches.get(tick, [])])], 0.)
      check(result)
      results.append(result)
    return decoder, results

  def test_bench(self):
    decoder, results = self.play("mr76_bench.log")
    scans = [r for r in results if r and r["status"] == "active"]
    self.assertGreater(len(scans), 100)
    self.assertEqual(decoder.losses, 0)
    self.assertEqual(decoder.blocked, "")
    # The capture starts with a person about 3 m out on the radar's left, which is positive here.
    people = [t for r in scans for t in r["tracks"] if 2.5 < t[1] < 3.5]
    self.assertGreater(sum(t[2] > 0 for t in people), len(people) * .8)

  def test_power_on(self):
    decoder, results = self.play("mr76_power_on.log")
    self.assertEqual(decoder.blocked, "")
    self.assertTrue(any(r and r.get("tracks") for r in results))


if __name__ == "__main__":
  unittest.main()
