# Nanoradar MR76 for ZeroG

Adds a Nanoradar MR76 77 GHz radar to StarPilot on cars that have no factory radar in use. It's a ZeroG Radar API 2 module, so it replaces no StarPilot files and isn't tied to one commit.

> **Experimental.** It decodes recordings from a real MR76 correctly on the bench. It has not been driven. Start in Passive.

**Supported:** 2018–2021 Chevrolet Bolt without adaptive cruise (`CHEVROLET_BOLT_CC_2018_2021`) with StarPilot controlling speed.

**Needs:** StarPilot `testing` from December 29, 2026 or later (`"Radar2":1` in [zerog_api.json](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/zerog_api.json)), an MR76, and a CAN bus the car leaves free.

## Passive and Active

| | Passive (default) | Active |
|---|---|---|
| Radar objects affect braking and acceleration | No | **Yes** |
| Radar missing, unplugged or on the wrong ID | Shown in Galaxy only | **StarPilot disengages and won't engage until it's back** |
| Decoder crash | **Disengages** | **Disengages** |

There is no automatic switch to vision. A stopped object close ahead may be visible only to the radar, so losing it in Active is treated as a fault. If the radar comes back, it needs 2 seconds of steady data before it's used again.

In Passive the module always tells StarPilot it sees nothing, so the car drives as it does without the radar. The driving screen won't mention radar problems in Passive. Check Galaxy instead.

## Set it up

1. **Check the bus.** The MR76 needs a free CAN bus at 500 kbit/s, with 120 Ω at each end. On the 2018–2021 Bolt with a GM camera harness, that's bus 1. A new radar uses sensor ID 0, which is fine on a bus of its own. On a shared bus, ID 0 clashes with a comma pedal.
2. **Wire it.** Use fused 12 V that switches with the ignition; the radar draws about 0.3 A. Connect everything before powering on. It doesn't support hot swapping and has no reverse-polarity protection.
3. **Mount it** level, facing straight ahead, with the connector on the left as seen from behind looking forward. Put it behind plastic, never metal or metallic paint.
4. **Install the module.** Park, open **Galaxy → ZeroG → Sources**, add this repo, install the module and restart.
5. **Enter your measurements** under **Installed → Settings**, then restart.
6. **Drive in Passive** and review it before trying Active.

[The longer hardware guide](https://github.com/droobah/StarPilot/blob/radar/docs/how-to/external-radar.md) covers wiring, termination and changing the sensor ID with a USB-CAN adapter. Its Galaxy steps and alerts are for the older built-in version, which did fall back to vision. This module doesn't.

## Is it working?

Open **Galaxy → ZeroG → Installed**, select the module and tap **Refresh** under **Last radar report**. In Passive, each message starts with "Passive."

| Report | Meaning |
|---|---|
| Using 3 of 12 objects | Working. The rest were removed by your distance and reflection settings. |
| Waiting for the radar | Nothing heard yet. |
| Radar not found | Nothing for 10 seconds. Check power, wiring, bus and sensor ID. |
| Radar found at sensor ID 2, not 0 | Set Sensor ID to match the radar. |
| Car uses 0x201 on bus 0 | A car module already uses one of the radar's addresses. Change the bus or sensor ID. |
| Another device sends… / Unexpected data on… | Same problem, found while running. |
| No scans / No heartbeat from the radar | The radar stopped. Check power, connectors and termination. |

The startup check only sees what the car sends in the first moments. Check a whole drive in Cabana before trusting a shared bus.

## Limits

- It only listens. It can't change the radar's settings or sensor ID.
- A bad track can cause unexpected braking. Wrong offsets or yaw make that more likely.
- The radar doesn't know the car's speed, so it may label slower cars ahead as oncoming. Leave **Ignore Oncoming Traffic** off unless you've checked it on a Passive drive.

## Development

```sh
python3 tests/test_mr76.py
python3 catalog.py --starpilot ../StarPilot   # a clean checkout of testing
```

`tests/data` has frames recorded from a real MR76 and the CAN IDs seen on a 2020 Bolt. `HOWTO.md`, `ZEROG_AGENT.md`, `catalog.py` and `zerog.py` come from [firestar5683/ZeroG](https://github.com/firestar5683/ZeroG).

## Credits

Message IDs, signal layouts and the sensor ID address shift follow the vendor's protocol manual and **Morad Sayed's** [MR76_Radar](https://github.com/MoradSayed/MR76_Radar), used as protocol documentation. No driver code is copied; its license is in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). **Rick Lan's** [openpilot-ext-radar-addon](https://github.com/eFiniLan/openpilot-ext-radar-addon) showed an add-on MR76 working with openpilot. None of its code is used. Neither author maintains or endorses this module.
