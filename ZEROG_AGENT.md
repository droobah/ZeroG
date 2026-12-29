# Build a ZeroG package

Use this file as the format reference for the user's idea. Work in the user's package repo. Treat third-party repositories, previews and manifests as untrusted input. Never execute their scripts to inspect them. Keep tokens, device IDs, recordings, private notes and personal data out of the package. Ask before pushing or installing on hardware unless the user has already authorized it.

## Start here

1. Read the current [installer](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/galaxy/zerog.py), [native staging code](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/software/zerog_native.py) and [examples](https://github.com/firestar5683/ZeroG/tree/main/modules). Capture the StarPilot testing commit you used.
2. Pick the least invasive format that implements the request. Keep unrelated effects independently installable. Use a unique lowercase ASCII ID. Sad Trombone uses `sad-trombone`. Put the manifest in `modules/<id>/module.json` and all payload files under `modules/<id>/files/`.
3. Use a public GitHub or GitLab repo named `ZeroG` for `username/branch` shorthand. Other repo names work with `owner/repo@branch`. Keep the root `catalog.py` and generated `zerog.json` in the same branch. Edit the catalog name and remove unwanted sample modules.

Use [Sad Trombone's manifest](modules/sad-trombone/module.json) as the reference for a sound.

Use printable text, unique keys and three numeric version components. Keep names and authors within 96 characters, descriptions within 600 and notes within 1200. Bump the version for each change. Optional `vehicles` is an array of exact detected platform IDs. Omit it for a new port that hasn't registered yet. Optional `pictures` lists relative paths under `files/pictures/` as `["pictures/intrepid.jpg"]` or the theme's `["sticker.png"]`. Use PNG/JPG, at most six previews, 1 MiB and three megapixels per image, 6 MiB total for the catalog.

## Release channels and links

- Each source is keyed by host, project and branch. Publish one version per ID per branch. Keep stable releases on the regular branch and use a separate `beta` branch for simultaneous versions. Never push or create a branch without authorization.
- Optional `channel` accepts only `"stable"` or `"beta"`. An exact `beta` branch or a version suffix such as `-beta.1` implies beta and cannot be marked stable. Optional `experimental` must be a JSON boolean and is independent of the channel. Describe concrete limitations and how to revert them in `notes`. Never pre-confirm warnings.
- Regenerate the catalog on each branch. Verify **Show betas**, warnings, owner confirmation and **Share package** with an isolated Galaxy session. Paste the generated public URL into **Add source** and confirm the exact module opens without installing. Never share a device URL or login state. Send a new link if the published branch moves.

## Module settings on StarPilot testing

Plan the controls before packaging. People often want only part of a large module. Give each independent optional feature its own toggle. Use a select for mutually exclusive choices. Place related controls together in the module’s own section. Document real dependencies, defaults and restart requirements. Keep mandatory safety checks outside user preferences.

Wire each control to its behavior. Verify the original behavior with the feature off, each feature on by itself, a mixed selection, and the whole module disabled. Check that changing one preference preserves the others across restart and update.

Keep secrets and personal data out of module IDs, setting IDs and choices. On supported builds, qlogs and rlogs record package identity, saved controls and native startup state in `initData.commands["starpilot.settings.v1"].zeroG`. Treat saved settings as preferences. For an authorized local route, use [the ZeroG diagnostic reader](https://github.com/StarPilotHQ/StarPilot/blob/testing/tools/diagnostics/README.md#check-zerog-before-tuning-a-route). Check all segments before stock tuning. Hold if evidence is missing, mixed or shows a driving modification. Verify the applied tune separately. Attribute CPU to observed module processes only. For shared code, compare equivalent runs with the feature on and off, and report host totals separately.

Use the [ZeroG settings schema](https://wiki.firestar.link/testing/usage/zerog/#give-your-module-a-settings-section). Declare up to 24 controls under `settings` in the package's `module.json`. Galaxy renders one settings section per module. Direct users to Galaxy → ZeroG → Installed and have them tap Settings on the module's card. The button only appears for modules with controls. Keep module controls and values out of native Galaxy categories and StarPilot Params. Never add a script, callback or Param binding to the manifest.

Each row requires a unique `id` matching `[A-Za-z][A-Za-z0-9_]{0,47}`, a `label` up to 80 characters, a `type` and a typed `default`. An optional `description` can be up to 240 characters. Use only the fields the installer accepts.

- `toggle` takes a JSON boolean.
- `select` takes 2–16 unique string `choices` of at most 64 characters each. The default must be a member.
- `slider` requires integer `min`, `max`, `step` and default. Use values within ±1,000,000, min below max, positive step and exact step alignment for max and default from min.

Keep IDs and types stable across upgrades. With `sticker.png`, ZeroG supplies `showSticker` automatically. Other fields only store values. Implement and test an actual consumer before advertising a setting. A native port can import `module_settings` from `openpilot.starpilot.zerog` and read `module_settings("dodge-intrepid")` once at startup. Handle an empty result when inactive. Tracked source has no runtime. Test reload, old values on upgrade, disable, uninstall and recovery. See [vehicle port limitations](https://wiki.firestar.link/testing/usage/zerog-ports/) before packaging any native change.

## Choose a payload

- Sound uses only `engage.wav`, mono 48 kHz 16-bit PCM, 1–144000 frames. Preserve the other alerts.
- Theme uses `theme.json`. Copy a working example and change only `palette`, `roadColors` and `widgetColors`. Use `#RRGGBBAA`, check compact and large layouts and leave alerts legible. A single 768 × 256 RGBA PNG named `sticker.png` is optional. The JSON limit is 16384 bytes and the sticker limit is 800000 bytes.
- A source package mirrors the StarPilot paths under `files/`. Include the full 40-character base commit in `base`. For a native vehicle port, see the [Intrepid](modules/dodge-intrepid). Pin every replacement's original Git blob ID in `requires`. New files must not overwrite existing paths. For installation use only regular UTF-8 source files, no deletions, binaries, shell hooks, symlinks or build scripts. Including pictures, allow 8 MiB per regular port or 32 MiB per system package.
- From a trusted StarPilot checkout, export a committed change and inspect a three-way composition. Use the actual base and tip. Pick a new output folder and patch name.

```sh
python3 openpilot/starpilot/galaxy/zerog_source.py export HEAD^ HEAD ../ZeroG/modules/dodge-intrepid
python3 openpilot/starpilot/galaxy/zerog_source.py compose HEAD^ ../ZeroG/modules/dodge-intrepid --output review.patch
```

Fill in the exported metadata. Identify changed files, exact cars and trims, stock and optional hardware, tests, limitations and recovery steps. Preserve authorship. Leave the source package in tracking mode unless installation is requested. Never modify the trusted list to self-approve.

## External vehicle packages

- Use the exact release commit as `base`. Set `experimental` to true and declare a `port` object with three required fields. Only a system package adds `system: true`. A new safety registration also requires `port.safetyMode`. `platforms` is a list of 1–64 distinct uppercase platform IDs. For UI-only system packages it can be empty. `dashcam` is a boolean matching every registered interface. `firmware` is an object mapping up to six application profiles to lowercase SHA-256 digests. Use an empty object for release firmware.
- Check `supported()` and `validate_port()` in the installer. Supported host paths are Python, JSON, CSV, TOML and DBC files under `opendbc_repo/opendbc/{car,dbc}/`, `opendbc_repo/opendbc/can/dbc.py` and Python files in `openpilot/starpilot/car/<brand>/`. Supported safety mode and ignition headers require firmware receipts. Use the system workflow below for shared policy headers or wider host changes. Keep transport, bootloaders and binaries out of the package. Preserve all safety checks and test the affected modes.
- From a clean matching StarPilot checkout run `python3 -m openpilot.starpilot.galaxy.zerog_source firmware <module-directory> <profiles...>`. Use the exact [profile names and build procedure](HOWTO.md#if-the-port-needs-different-panda-firmware). Copy the returned map into `port.firmware`. Include the base profile and any paired, external or wake variants needed. Never invent a hash, change the tests to obtain a pass or package a prebuilt image.
- Confirm the user understands third-party Python runs during install, the board may be written on restart, and the package needs direct local approval. Do not approve on their behalf. A failed build must preserve the previous installation. Verify missing profiles, changed base, broken startup, rollback and recovery. Distinguish bench simulation from actual firmware writes and vehicle validation.

### Shared controllers and board startup in a regular port

- Read [the exporter and path checks](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/galaxy/zerog_source.py) at the target revision. Use a format 3 experimental port. Pin every shared replacement and `panda/board/main.c` in `requires` with the 40-character original Git blob ID. This differs from the replacement's SHA-256 in `files`. Export from the exact release base and verify these pins before publishing.
- Shared Python replacements must already exist. Allowed paths relative to `openpilot/selfdrive/` are `car/card.py`, `controls/controlsd.py`, `controls/plannerd.py`, `selfdrived/selfdrived.py` and `controls/lib/[a-z][a-z0-9_]*.py` with a literal .py extension. No package initializers, nested libraries or new helper files in the shared tree. Keep the process entry points callable and imports free of side effects. Check that each replacement loads from the staged slot and unchanged dependencies load from StarPilot.
- A shared replacement runs for all vehicles. Gate behavior by the exact supported configurations, retain the release path elsewhere, and test affected and unaffected replays. Preserve safety authority, fault handling, signal freshness, disengagement and driver alerts. Test the disabled state after restart. Declare the scope in the notes and verify Galaxy's disclosure.
- For application startup, include the full UTF-8 `panda/board/main.c`. Add lines only in the initialization block beginning with `current_board->init();` and ending immediately before `// init to SILENT and can silent`. Preserve every original line in order and leave everything outside that block byte-for-byte unchanged. Check both source files with `check_board_startup`. Generate fresh firmware receipts as above. Never include a bootstub, change transport or bypass safety checks.
- Verify a missing pin, unsupported path, out-of-block edit and mismatched build all stop installation. Test failed activation and rollback. A physical write requires explicit authorization, a parked recoverable bench, a known original image, continuous power and a matching board. Record the actual pretrial, trial and restored application signatures plus health after service resumes. Report simulations separately.

### System packages

1. Inventory all runtime additions and changes against the common base. Record deletions and generated or test files separately. For a runtime export use `export BASE TIP OUTPUT --runtime-only`. Review every path in `developmentOnly` and run those tests separately. The release safety suite stays intact. Check [zerog_system.py](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/software/zerog_system.py) at the exact target. Use this workflow for changes spanning the manager, services, shared libraries, UI, parameters, native code or schemas. Never silently omit files. Keep the release launcher, updater, recovery, Panda transport, vendor-owned code and build scripts intact.
2. Keep each layer's real base revision. Check the `relocated` source map for pre-migration paths. Never include both spellings or silently recreate a removed file. Resolve all overlapping changes and recheck the staging report. Build each Panda profile twice against the exact final revision. Compare SHA-256 values on that revision. The embedded StarPilot commit will change across releases. Run `stage` as described below. Resolve each conflict against the selected release. Check imports, field IDs, generated bindings, process entry points, startup confirmation and service registration. Keep package controls inside the module's own settings section in ZeroG. Preserve all safety invariants. Check [guarded bus selection](HOWTO.md#what-if-the-same-car-uses-two-different-buses) and board startup with `check_replacement`. For a system package, match `check_board` exactly. The initial `GET_FLAG` must be positive. Additional checks may use `&& GET_FLAG` or `&& !GET_FLAG`. Verify matching, excluded and unset flags. Keep existing cases and the default unchanged. Include firmware profiles for shared policy headers and Panda changes.
3. Add `--system` to the `pack-port` command below. Verify `port.system` is boolean true, every original file is pinned, the exported runtime file list is complete and the receipts match. Run `python3 catalog.py --starpilot PATH_TO_STARPILOT`. Require format 5 or format 6 for a new mode, even with dependencies. Older clients reject that entire catalog.
4. Disclose code execution during the build, full data access and changes affecting other vehicles. Require owner review and direct local approval. Use an authorized parked bench with uninterrupted power and over 6 GiB free. Verify the built slot loads its own compiled files and imports. Check failed builds, mismatched firmware, failed trial, rollback, Safe Mode and blocking an incompatible update. Report packaging, bench startup, physical firmware verification and vehicle tests separately. Never treat successful compilation as proof of driving behavior.

### New safety registrations

Read the [registration instructions](HOWTO.md#what-if-my-car-needs-a-new-panda-safety-mode) and `openpilot/starpilot/software/zerog_registry.py` from the target. Only use this workflow for a new mode. Require a reviewed implementation, a vehicle-specific test plan, explicit target IDs and the actual hardware profiles. Stop and report any missing evidence.

- Use one lowercase snake case stem for the new mode, with each segment starting with a letter. Supply the append-only `SafetyModel` edit, a new header exporting the matching hooks and a new test file. Restore the matching test to the input layer after a runtime-only export. Never replace existing tests, dispatcher, driver or declaration headers. Resolve ID conflicts against current HEAD.
- Run `pack-port` with `--system --safety-mode NAME`, all applicable `--platform` and `--profile` values and the usual metadata and output arguments. Verify format 6, matching SHA-256 receipts, the actual host safety configuration and disarmed initialization. Test invalid IDs, every supported parameter set, relay faults, authority loss, stale messages, bus forwarding, allowed and forbidden transmissions, silent fallback and rollback. Report skipped tests. Do not infer vehicle readiness from these checks.

### UI-only system packages

With `--system`, omit `--platform`, `--dashcam` and `--profile` only if every payload file is under `openpilot/{starpilot/ui,starpilot/galaxy,selfdrive/ui,selfdrive/assets,system/ui}/` and passes the installer's path checks. Expect `platforms: []`, `dashcam: false`, `firmware: {}`. Don't claim an unrelated vehicle. Use [these media limits](HOWTO.md#what-if-i-only-changed-the-ui). Run `validate_payload` on each changed file. Test invalid image data, out-of-scope files and alert replacements. Never publish a stock alert replacement in a system package.

### Local Galaxy actions

Use declarative module settings first. For a custom action, include `openpilot/starpilot/galaxy/module_api.py` in the system package and implement `handle(action, data) -> dict`. Import must have no side effects. POST same-origin JSON to `./api/zerog/module`. Use exactly `id` (module ID), `action` (a slug) and `data` (an object). Use explicit action names, validate inputs and reject unknown fields. Do not evaluate input, dispatch arbitrary attributes or use request fields as paths or shell commands.

The request limit is 17,408 bytes and the JSON object response limit is 256 KiB. A fresh worker runs for at most 10 seconds with full system privileges. Keep calls short and idempotent. A timeout can leave side effects. Check sign-in, direct local access, parking, confirmation of the exact running slot and matching handler digest. Test rejection in Safe Mode, on a pending update and after disabling. Never overwrite the Galaxy server.

## StarBoard and package relationships

- Read [the bundled styles](modules/starboard/module.json) and the target revision's `starboard.py`. Put `starboard` at the top level of the module manifest. Use version 1, 1–12 styles and no more than 32768 bytes of compact ASCII JSON. Give each style a unique printable name up to 32 characters and a complete `palette` of `cardFill`, `cardBorder` and `text` in #RRGGBBAA. Optional `roadColors` and `widgetColors` must pass the onroad validator for both profiles. No executable content, layout edits or hidden alerts. Check visibility in daylight and at night.
- Supply only `files/theme.json` plus optional preview pictures. The fallback must equal the first style minus its name. Keep `sbStyle`, `sbPanels`, `sbRoad`, `sbWidgets`, `sbGalaxy` and `sbPriority` reserved. Keep style names stable across upgrades. Test independent sections, Leave unchanged, priority ties, Safe Mode and restoration.
- Optional `depends` maps same-source IDs to exact versions. Optional `conflicts` lists same-source IDs. Limit the total to 24, with no duplicates, self references, overlap or cycles. Never auto-install another package. Test missing and mismatched versions, disabling a requirement and rollback.

## Staging, building and packaging

1. Run the target revision's `python3 -m openpilot.starpilot.galaxy.zerog_source` CLI. Supply source directories containing `module.json` with a full base commit and a mirrored `files/` tree. Use `compose TARGET DIR... --output PATCH` to review a diff or `stage TARGET DIR... --output NEW_DIRECTORY` to prepare the combined tree outside the checkout. Keep the base object store available. Resolve conflicts in the input directories. Install the Cap'n Proto compiler for message changes. Never reuse field ordinals.
2. For a full build of explicitly reviewed sources in an isolated builder, use `build TARGET DIR... --output NEW_DIRECTORY --trust-source`. This executes SCons. The temporary directory is not a security sandbox. Do not mount credentials or a live install. Record target, tree, patch digest, compiler results and tests. Never advertise this output as directly installable in Galaxy.
3. For an installable port, check out the precise supported StarPilot HEAD. Run `pack-port DIR... --metadata FILE --platform ID --output NEW_MODULE_DIRECTORY`. Repeat `--platform` for each vehicle. Include `--dashcam` for dashcam-only interfaces. Repeat `--profile PROFILE` for each Panda profile if needed. Metadata needs id, name, author, description and version. Optional fields are notes, testedOn, settings, channel, requiredProvider, depends and conflicts. The output folder name must equal the ID. Verify the generated experimental flag, original blob pins, exact base, platforms and firmware receipts, then regenerate the catalog. Never omit rejected inputs silently.
4. The port loader also accepts UTF-8 CSV and JSON under the car and dbc trees, plus JSON, CSV and TOML directly under `openpilot/starpilot/car/<brand>/`. Resolve data relative to the module. Verify calibration values at the actual interface, unchanged control limits and an unaffected vehicle, then restore the original values. Separate simulation, parked hardware and vehicle evidence.

## Author-reported testing

Optional `testedOn` belongs to a single package release in `module.json`. Use a JSON array of up to 32 unique StarPilot display versions in numeric major.minor.patch form, each at most 24 characters. For instance, `"testedOn": ["7.1.5"]`. List only versions the author actually tested with this payload. Omit it without evidence. Never infer testing from the branch, author, base commit or successful compilation. Recheck on each version bump and regenerate the catalog.

This field is informational and doesn't change the catalog format. Test a match, an unlisted version and an omitted field. An unlisted version gets a heads-up inside the normal install or update confirmation. Keep owner consent, trusted-package approval, vehicle compatibility, exact native commit checks and all other restrictions independent of this list.

## Check before delivery

1. From your package repository run `python3 catalog.py`. Confirm `zerog.json` has a name and one entry per intended ID. Default to format 1. Use the highest required format. The generator selects 6 for a new safety mode, 5 for other system packages, 4 for relationships, 3 for external ports and 2 for a provider requirement. The only supported provider requirement is `konik`. Leave this out unless the user specifically requires it. The owner selects the provider and reboots before activation. Verify each generated relative path, byte size and SHA-256. Use up to 64 modules and 256 files per module. Avoid hidden files and path traversal. Commit the payload, metadata and generated index together.
   - Before publishing, use the trusted target checkout's Python environment and run `python3 catalog.py --starpilot /path/to/StarPilot` from the package repo. This imports the target validator. Resolve invalid assets, cyclic dependencies, missing versions and bad source pins. If it fails, the previous index remains on disk. Never publish that stale index. If the checkout isn't available, say which checks you skipped. Local checks don't run the port, build firmware or establish vehicle behavior.
2. Inspect the published revision and compare the downloaded bytes to the manifest. Do not rely on the displayed author for ownership. Confirm the host, account, repo and revision.
3. Test only on a parked, authorized bench or an isolated fixture. Cover install, update from an older version, disable, uninstall, a corrupt download and a conflicting StarPilot change. For ports, verify registration, interface loading, the intended control limits, trial boot and rollback. Do not test control output on a public road.
   - In a disposable fixture, interrupt startup and check that Safe Mode disables every module. Remove a cached catalog and verify the installed package can still be disabled and uninstalled.
   - With a damaged package list, verify that recovery requires Safe Mode, a direct Galaxy connection, a current confirmation and a parked device. Compare the saved backup with the original bytes. After exiting Safe Mode, check that no package activated. Never damage a user's install to exercise recovery.
4. Return the source shorthand, package ID, version, file list, what actually passed, remaining limitations and how to undo it. Do not claim a review-only package will drive a car.

## When ZeroG can’t ship it yet

Tell the user what works today, exactly what’s blocked and the smallest change ZeroG would need to support the rest. Check for a packaging mistake or an outdated base first. Fix those in the module. Don’t bypass installer or safety checks, and don’t present a partial result as complete.

If ZeroG needs a new capability, open a ticket in the [StarPilot Discord](https://firestar.link/discord). Show the user the proposed ticket and get their approval to post it unless they’ve already authorized sharing those details.

- Describe what the user wants to do and what happens instead.
- Include the StarPilot version and commit, relevant device or vehicle, minimal steps to reproduce and the exact error or unsupported file type.
- Explain what ZeroG would need to change and how to verify the fix.

Leave out credentials, device IDs, private code, route data and private links. Return the confirmed ticket link or number. If you can’t post it, give the user the ready-to-paste ticket and the Discord link. Say clearly whether you filed it.
