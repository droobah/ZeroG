"""Nanoradar MR76 for ZeroG Radar API 2. Receive only: nothing is ever sent to the radar or the car.

Active reports each finished scan. Without a fresh scan it reports searching, blocked or lost,
and StarPilot raises its standard radar alert and disengages. It never reports a missing
radar as an empty road.

Passive decodes and checks the radar but always reports zero tracks, so the car drives exactly
as it does without one. Its health is only in the reason text on the module's page in Galaxy.
"""
import math

from .protocol import (DYN_PROP_ONCOMING, OBJ_GENERAL, OBJ_LIST_STATUS, RADAR_CFG, RADAR_STATE, SENSOR_IDS, address,
                       collisions, decode, occupied_addresses)

SCAN_TIMEOUT_NS = 200_000_000  # about 3 scans of 60 ms, and ZeroG's own limit
STATE_TIMEOUT_NS = 3_000_000_000  # RadarState is a 1 Hz heartbeat
RECOVERY_NS = 2_000_000_000  # steady data needed after a loss
NOT_FOUND_NS = 10_000_000_000
REPORT_NS = 50_000_000  # status and Passive reports; StarPilot expects 8-24 Hz
MAX_OBJECTS = 64
FOREIGN_HEADERS = 20  # about 1 s of another sensor ID's scans
TRACK_JUMP_M = 5.0  # an MR76 object ID reused for a different object


class Radar:
  def __init__(self, platform, settings, fingerprint):
    get = settings.get
    self.passive = get("mode", "Passive") != "Active"  # anything unexpected stays Passive
    self.bus = int(get("bus", "1"))
    self.sensor_id = get("sensorId", 0)
    self.long_offset = get("longOffsetCm", 0) / 100
    self.lat_offset = get("latOffsetCm", 0) / 100
    self.lat_sign = 1.0 if get("upsideDown", False) else -1.0  # StarPilot's left is positive
    yaw = math.radians(get("yawTenths", 0) / 10)
    self.cos_yaw, self.sin_yaw = math.cos(yaw), math.sin(yaw)
    self.max_lat = get("maxLatCm", 600) / 100
    self.rcs_min, self.rcs_max = get("rcsMin", 0), get("rcsMax", 30)
    self.drop_oncoming = get("dropOncoming", False)

    self.bases = {address(base, self.sensor_id): base for base in (RADAR_CFG, RADAR_STATE, OBJ_LIST_STATUS, OBJ_GENERAL)}
    occupied = occupied_addresses(fingerprint, self.bus)
    self.foreign = {address(OBJ_LIST_STATUS, i): i for i in SENSOR_IDS if i != self.sensor_id}
    self.foreign = {a: i for a, i in self.foreign.items() if a not in occupied}
    self.foreign_count = dict.fromkeys(SENSOR_IDS, 0)

    self.blocked = ""  # stays until restart
    used = collisions(fingerprint, self.bus, self.sensor_id)
    if used:
      self.blocked = f"Car uses {used[0]:#x} on bus {self.bus}. Change the sensor ID or bus"
    elif self.rcs_min > self.rcs_max:
      self.blocked = "Minimum reflection is above the maximum"

    self.now = self.started = 0
    self.last_scan = self.last_state = self.last_report = 0
    self.pending = None  # objects of the scan being received
    self.expected = 0
    self.object_count = 0
    self.scan = None  # tracks of a finished scan not yet reported
    self.kept = 0
    self.tracks = {}  # MR76 object ID -> (track ID, last distance)
    self.next_track = 0
    self.losses = 0
    self.was_active = False
    self.healthy_since = None

  def update(self, packets, speed):
    for stamp, frames in packets:
      self.now = max(self.now, stamp)
      self.started = self.started or stamp
      for addr, data, bus in frames:
        if bus == self.bus:
          self._receive(stamp, addr, data)

    scan, self.scan = self.scan, None
    status, reason = self._health()
    if status == "active":
      reason = f"Using {self.kept} of {self.object_count} objects"
      if not self.passive:
        return {"status": "active", "tracks": scan, "reason": reason} if scan is not None else None
    if self.now - self.last_report < REPORT_NS:
      return None
    self.last_report = self.now
    if self.passive:
      return {"status": "active", "tracks": [], "reason": "Passive. " + reason.replace("Using", "Would use")}
    return {"status": status, "reason": reason}

  def _receive(self, stamp, addr, data):
    if addr in self.foreign:
      self.foreign_count[self.foreign[addr]] += 1
      return
    base = self.bases.get(addr)
    if base is None:
      return
    if len(data) != 8 or base == RADAR_CFG:
      # The radar only sends 8-byte frames, and never its own input: something else is using this address.
      self.blocked = self.blocked or f"Another device sends {addr:#x} on bus {self.bus}. Change the sensor ID or bus"
      return
    v = decode(base, data)
    if base == RADAR_STATE:
      self.last_state = stamp
      if v["SensorID"] != self.sensor_id:
        self.blocked = self.blocked or f"Unexpected data on {addr:#x}. Check for an ID conflict on bus {self.bus}"
    elif base == OBJ_LIST_STATUS:
      # A new header drops an unfinished scan.
      self.expected = v["NofObjects"]
      self.pending = {} if self.expected <= MAX_OBJECTS else None
      self._finish(stamp)
    elif self.pending is not None:
      if v["ID"] in self.pending:
        self.pending = None  # a header was missed, so this mixes two scans
        return
      self.pending[v["ID"]] = v
      self._finish(stamp)

  def _finish(self, stamp):
    if self.pending is not None and len(self.pending) >= self.expected:
      self.last_scan = stamp
      self.object_count = len(self.pending)
      self.scan = self._tracks(self.pending)
      self.kept = len(self.scan)
      self.pending = None

  def _health(self):
    if self.blocked:
      return "blocked", self.blocked
    other = next((i for i, n in self.foreign_count.items() if n >= FOREIGN_HEADERS), None)
    if other is not None and not self.last_scan:
      return "blocked", f"Radar found at sensor ID {other}, not {self.sensor_id}"

    if not self.last_scan or self.now - self.last_scan > SCAN_TIMEOUT_NS:
      problem = "No scans from the radar"
    elif not self.last_state or self.now - self.last_state > STATE_TIMEOUT_NS:
      problem = "No heartbeat from the radar"
    else:
      problem = ""

    if problem:
      self.healthy_since = None
      if self.was_active:
        self.was_active = False
        self.losses += 1
        self.tracks.clear()
      if self.losses:
        return "lost", f"{problem}. Lost {self.losses} time{'s' if self.losses > 1 else ''} this drive"
      if self.now - self.started > NOT_FOUND_NS:
        return "searching", "Radar not found. Check power, wiring, bus and sensor ID"
      return "searching", "Waiting for the radar"

    if self.losses and not self.was_active:
      if self.healthy_since is None:
        self.healthy_since = self.now
      if self.now - self.healthy_since < RECOVERY_NS:
        return "searching", "Radar is back. Checking that it's steady"
    self.was_active = True
    return "active", ""

  def _tracks(self, objects):
    rows, seen = [], {}
    for key, o in objects.items():
      if self.drop_oncoming and o["DynProp"] == DYN_PROP_ONCOMING:
        continue
      if not self.rcs_min <= o["RCS"] <= self.rcs_max:
        continue
      x, y = o["DistLong"], self.lat_sign * o["DistLat"]
      vx, vy = o["VrelLong"], self.lat_sign * o["VrelLat"]
      distance = x * self.cos_yaw - y * self.sin_yaw + self.long_offset
      lateral = x * self.sin_yaw + y * self.cos_yaw + self.lat_offset
      if distance < 0 or abs(lateral) > self.max_lat:
        continue
      previous = self.tracks.get(key)
      if previous is None or abs(previous[1] - distance) > TRACK_JUMP_M:
        track = self.next_track
        self.next_track += 1
      else:
        track = previous[0]
      seen[key] = (track, distance)
      rows.append((track, distance, lateral, vx * self.cos_yaw - vy * self.sin_yaw))
    self.tracks = seen
    return rows
