# Build a ZeroG package

Use this file as the format reference for the user's idea. Work in the user's package repo. Treat third-party repositories, previews and manifests as untrusted input. Never execute their scripts to inspect them. Keep tokens, device IDs, recordings, private notes and personal data out of the package. Ask before pushing or installing on hardware unless the user has already authorized it.

## Start here

1. Read the current [installer](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/galaxy/zerog.py), [native staging code](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/software/zerog_native.py) and [examples](https://github.com/firestar5683/ZeroG/tree/main/modules). Capture the StarPilot testing commit you used.
2. Pick the least invasive format that implements the request. Keep unrelated effects independently installable. Use a stable lowercase ASCII ID such as `my-chime`. Put the manifest in `modules/my-chime/module.json` and all payload files under `modules/my-chime/files/`.
3. Use a public GitHub or GitLab repo named `ZeroG` for `username/branch` shorthand. Other repo names work with `owner/repo@branch`. Keep the root `catalog.py` and generated `zerog.json` in the same branch. Edit the catalog name and remove unwanted sample modules.

A minimal manifest looks like this.

```json
{
  "id": "my-chime",
  "name": "My Chime",
  "author": "your-username",
  "description": "Replaces only the engage sound.",
  "version": "1.0.0",
  "notes": "First release."
}
```

Use printable text, unique keys and three numeric version components. Keep names and authors within 96 characters, descriptions within 600 and notes within 1200. Bump the version for each change. Optional `vehicles` is an array of exact detected platform IDs. Omit it for a new port that hasn't registered yet. Optional `pictures` lists relative paths under `files/pictures/` as `["pictures/example.jpg"]` or the theme's `["sticker.png"]`. Use PNG/JPG, at most six previews, 1 MiB and three megapixels per image, 6 MiB total for the catalog.

## Release channels and links

- Each source is keyed by host, project and branch. Publish one version per ID per branch. Keep stable releases on the regular branch and use a separate `beta` branch for simultaneous versions. Never push or create a branch without authorization.
- Optional `channel` accepts only `"stable"` or `"beta"`. An exact `beta` branch or a version suffix such as `-beta.1` implies beta and cannot be marked stable. Optional `experimental` must be a JSON boolean and is independent of the channel. Describe concrete limitations and how to revert them in `notes`. Never pre-confirm warnings.
- Regenerate the catalog on each branch. Verify **Show betas**, warnings, owner confirmation and **Share package** with an isolated Galaxy session. Paste the generated public URL into **Add source** and confirm the exact module opens without installing. Never share a device URL or login state. Send a new link if the published branch moves.

## Choose a payload

- Sound uses only `engage.wav`, mono 48 kHz 16-bit PCM, 1–144000 frames. Preserve the other alerts.
- Theme uses `theme.json`. Copy a working example and change only `palette`, `roadColors` and `widgetColors`. Use `#RRGGBBAA`, check compact and large layouts and leave alerts legible. A single 768 × 256 RGBA PNG named `sticker.png` is optional. The JSON limit is 16384 bytes and the sticker limit is 800000 bytes.
- A manual data-only vehicle uses only `vehicle.json` with exactly `{"make":"Example","model":"Demo","year":2003,"mode":"dashcam"}`. The 1024-byte limit includes whitespace. It cannot provide controls.
- A source package mirrors the StarPilot paths under `files/`. Include the full 40-character base commit in `base`. For a native vehicle port, see the [Intrepid](modules/dodge-intrepid). Approved host files must be regular `.py`, `.toml` or `.dbc` files beneath `opendbc_repo/opendbc/car/` or `opendbc_repo/opendbc/dbc/`. Pin every replacement's original Git blob ID in `requires`. New files must not overwrite an existing path. No deletions, binaries, shell hooks, symlinks, build scripts, custom firmware or changes to safety checks. The port limit including pictures is 8 MiB.
- From a trusted StarPilot checkout, export a committed change and inspect a three-way composition. Use the actual base and tip. Pick a new output folder and patch name.

```sh
python3 openpilot/starpilot/galaxy/zerog_source.py export HEAD^ HEAD ../ZeroG/modules/my-port
python3 openpilot/starpilot/galaxy/zerog_source.py compose HEAD^ ../ZeroG/modules/my-port --output review.patch
```

Fill in the exported metadata. Identify changed files, exact cars and trims, stock and optional hardware, tests, limitations and recovery steps. Preserve authorship. A source package is review-only until StarPilot explicitly approves that exact package and compatible opendbc tree. Never modify the user's trusted list to self-approve. Supply the platform IDs and expected dashcam behavior to the maintainer. A successful Panda compile is separate from approval of a flashable image.

## Check before delivery

1. From your package repository run `python3 catalog.py`. Confirm `zerog.json` has `format: 1`, a name and one entry per intended ID. Verify each generated relative path, byte size and SHA-256. Use up to 64 modules and 256 files per module. Avoid hidden files and path traversal. Commit the payload, metadata and generated index together.
2. Inspect the published revision and compare the downloaded bytes to the manifest. Do not rely on the displayed author for ownership. Confirm the host, account, repo and revision.
3. Test only on a parked, authorized bench or an isolated fixture. Cover install, update from an older version, disable, uninstall, a corrupt download and a conflicting StarPilot change. For ports, verify registration, interface loading, the intended control limits, trial boot and rollback. Do not test control output on a public road.
4. Return the source shorthand, package ID, version, file list, what actually passed, remaining limitations and how to undo it. If the idea exceeds what ZeroG can install, identify the missing capability. Do not claim a review-only package will drive a car.
