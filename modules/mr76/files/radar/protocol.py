"""Nanoradar MR76 CAN protocol: addresses, signal layouts and startup ID checks.

Layouts follow the vendor's MR76 Communication Protocol and the BSD-3 MR76_Radar driver
(github.com/MoradSayed/MR76_Radar), and were confirmed on frames from a real radar.
Both give each Motorola signal by its least significant bit, as here.
"""

SENSOR_IDS = range(8)
SENSOR_ID_STRIDE = 0x10  # every address moves by this much per sensor ID

RADAR_CFG = 0x200
RADAR_STATE = 0x201
OBJ_LIST_STATUS = 0x60A
OBJ_GENERAL = 0x60B
SW_VERSION = 0x700

# signal: (least significant bit, size, factor, offset)
SIGNALS = {
  RADAR_STATE: {"SensorID": (32, 3, 1, 0)},
  OBJ_LIST_STATUS: {"NofObjects": (0, 8, 1, 0)},
  OBJ_GENERAL: {
    "ID": (0, 8, 1, 0),
    "DistLong": (19, 13, 0.2, -500),  # m
    "DistLat": (24, 11, 0.2, -204.6),  # m, positive to the right (confirmed on the bench)
    "VrelLong": (46, 10, 0.25, -128),  # m/s
    "DynProp": (48, 3, 1, 0),
    "VrelLat": (53, 9, 0.25, -64),  # m/s
    "RCS": (56, 8, 0.5, -64),  # dBsm
  },
}
DYN_PROP_ONCOMING = 2

# Every MR76 base address, including ones this decoder ignores. Inputs would reconfigure the
# radar if a car module sent them; outputs could confuse a car module listening there.
MR76_ADDRESSES = (0x200, 0x201, 0x400, 0x401, 0x402, 0x403, 0x404, 0x405, 0x406, 0x408,
                  0x60A, 0x60B, 0x60C, 0x60D, 0x60E, 0x700)


def address(base, sensor_id):
  return base + SENSOR_ID_STRIDE * sensor_id


EVERY_ADDRESS = frozenset(address(base, i) for base in MR76_ADDRESSES for i in SENSOR_IDS)


def decode(base, data):
  """Decode one 8-byte frame."""
  word = int.from_bytes(data, "big")
  values = {}
  for name, (lsb, size, factor, offset) in SIGNALS[base].items():
    shift = (7 - lsb // 8) * 8 + lsb % 8
    values[name] = ((word >> shift) & ((1 << size) - 1)) * factor + offset
  return values


def occupied_addresses(fingerprint, bus):
  """Addresses the car itself sent on this bus at startup.

  The MR76 usually powers up with the car, so its own output is in the fingerprint too and
  must not count as the car's. That short window can catch it early, with only an empty list
  header: a header counts as a radar if another of its regular messages is there, or if
  nothing but MR76 addresses is on the bus.
  """
  seen = fingerprint.get(bus, {})
  only_radar = EVERY_ADDRESS.issuperset(seen)
  own = set()
  for i in SENSOR_IDS:
    if seen.get(address(OBJ_LIST_STATUS, i)) == 8 and (
        only_radar or any(seen.get(address(base, i)) == 8 for base in (OBJ_GENERAL, RADAR_STATE, SW_VERSION))):
      # The radar never sends its own input.
      own.update(address(base, i) for base in MR76_ADDRESSES if base != RADAR_CFG)
  return frozenset(seen) - own


def collisions(fingerprint, bus, sensor_id):
  """MR76 addresses for this sensor ID that the car already uses on this bus."""
  occupied = occupied_addresses(fingerprint, bus)
  return [a for a in (address(base, sensor_id) for base in MR76_ADDRESSES) if a in occupied]
