# Make your own ZeroG module

If you asked us to make StarPilot play a sad trombone every time you engage, we'd probably tell you no.

So now you can add it without us.

Using an AI agent? [Point it here](ZEROG_AGENT.md) and tell it what you want to build.

## Start with one sound

1. Fork the [example ZeroG repo](https://github.com/firestar5683/ZeroG) and clone **your fork**. Leave the repo name as `ZeroG` if you want people to add it with just your username.
2. Keep `catalog.py` and `modules/sad-trombone`. Delete the other example folders from your copy. Change `Firestar’s Workshop` in `catalog.py` to whatever you want to call your repo.
3. Replace `modules/sad-trombone/files/engage.wav` with your sound. Keep the filename. Use a mono, 48 kHz, 16-bit PCM WAV, three seconds max.
4. Edit [module.json](modules/sad-trombone/module.json). Change the name, author and description. If you're publishing your own module, give it a new ID and rename the folder to match.

The folder and `id` have to match. Keep that ID when you update it or people will end up with two different modules.

From the top of your repo, run

```sh
python3 catalog.py
git status --short
```

That first command writes `zerog.json`. It's the file Galaxy reads to see what's in your repo. Commit it **and** the files you changed, then push. Don't hand edit the hashes. If you change one byte in the WAV and forget to rerun the script, ZeroG will refuse to install it.

Here’s the layout for Sad Trombone before you rename the folder.

```text
catalog.py
zerog.json
modules/
  sad-trombone/
    module.json
    files/
      engage.wav
```

## Check it before you push

If you've got StarPilot checked out next to your ZeroG repo, activate StarPilot's Python environment and run this from ZeroG.

```sh
python3 catalog.py --starpilot ../StarPilot
```

Use the path to your own trusted checkout. This runs that copy of Galaxy's checks on your files. It'll catch things like a WAV in the wrong format or a package that needs a version you forgot to include. If it fails, the old `zerog.json` stays put. Fix the error and run the command again.

For an external port, check out the exact StarPilot commit you built it for. This checks the original files and the package. You'll still need to try the install, startup and rollback on your bench.

## Try it before you post it

Park, open **Galaxy → ZeroG → Sources**, pick GitHub or GitLab and type `your-username/main`. If your repo is named something else, use `your-username/repo-name@main`. Use your actual branch name. The repo has to be public.

Open your module. Check the owner, the files and the version. Install it, disable it and make sure you get your old sound back. If somebody else forks your repo they can leave your name in the author field. Check who's actually hosting it before you install anything.

For the next change, bump `version`, add a sentence in `notes` saying what you fixed, run `python3 catalog.py` again and push both changes. In **Sources**, tap **Check for updates**. Open **Updates** and try upgrading the copy you already installed. A fresh install won't tell you if you broke the upgrade.

## Which versions of StarPilot did you test?

If you tried this version of your module on StarPilot 7.1.5, add `"testedOn": ["7.1.5"]` to its `module.json`. If you tried it on more than one release, put them in the same list. Leave it out if you haven't tested it yet.

Galaxy shows the versions you listed. Somebody running a different release gets a heads-up when they tap **Install**. They can still try it. A real file conflict or a port built for the wrong commit will still stop the install.

When you bump your module's version, check that list again. We don't want people seeing what worked three versions ago.

## Want a few people to try it first?

Keep the working version on `main`. Put your test version on a branch called `beta` and have them add `your-username/beta` in Galaxy. Under **Browse**, turn on **Show betas**. Disable the old copy before trying the other branch if they both change the same thing.

You can also put `"channel": "beta"` in one module's `module.json`. Versions like `1.1.0-beta.1` count as betas too. When you're ready, publish `1.1.0` on your normal branch and remove the beta field. Don't reuse the same version number.

If something's still a little sketchy, put `"experimental": true` in the manifest and explain why in `notes`. That's a separate warning. You can have an experimental module on either channel. Run `python3 catalog.py` and commit the new index with your changes.

Open your module and tap **Share package**. The other person can paste the link in **Add source**. It points to that specific copy. If you've pushed again and they can't find that revision, send a fresh link.

## What else can I put in files/?

- **A theme.** Copy [theme.json](modules/starboard/files/theme.json). Try changing the text color first. Colors are `#RRGGBBAA`. The last two digits are opacity. Check both `compact` and `large`. If you want a sticker, add a transparent 768 × 256 RGBA PNG named `sticker.png` next to it.
- **Pictures.** Put a JPG or PNG in `files/pictures/` and add `"pictures": ["pictures/intrepid.jpg"]` to `module.json`. You can also use `["sticker.png"]`. Keep each preview under 1 MiB.
- **A vehicle restriction.** Set `"vehicles"` to a list of exact StarPilot platform IDs. Leave it out if the module works on everything. Don't use the marketing name here.

Keep separate things separate. Somebody might actually like your theme and hate your sound. Give them two folders and let them pick. StarBoard themes can layer over each other. Two sounds can’t both own the engage clip.

## Make a StarBoard theme

[Copy the StarBoard folder](modules/starboard). Give it your own folder name and ID. Open [module.json](modules/starboard/module.json) and look at the first entry under `starboard.styles`. That's Nebula. Change the colors, give it a name and delete any styles you don't want. You can keep up to 12.

- `palette` sets the panel fill, border and text. Galaxy uses the border color for its accent.
- `roadColors` is for the path, edges and lane lines. Set `pathMode` to `color` if you want the path to use your color.
- `widgetColors` lets you pick a color for just one thing, like the speed or clock. Check both screen sizes. The speed widget on the large screen and the one on the compact screen have different names.

Keep [files/theme.json](modules/starboard/files/theme.json) identical to the first style with the `name` field removed. That's what an older version of ZeroG will use. Run `python3 catalog.py` again.

Once you install StarBoard, open **Galaxy → ZeroG → Installed** and tap **Settings** on its card. Choose a style, then try mixing in another road color. **Leave unchanged** lets the next layer underneath show through. Bigger priority numbers win. If two are the same, the one you installed last wins. Turn everything off and your original layout and colors should still be there.

## What if my module needs another module?

Put `depends` in `module.json` with the other module's ID as the key and the exact version as the value. Use `conflicts` for an array of IDs that can't run alongside yours. Both look in your source. Nobody gets a second package installed behind their back. They'll see what they need to install or disable. Don't make two packages require each other.

## Where do the toggles go?

If you're putting five things in one module, somebody's going to want two of them. Give people a switch for each thing they can use on its own. If two features have to work together, say why.

Keep your controls in your module's own section. People get there by tapping **Settings** on its card in **ZeroG → Installed**. For a bigger project, put related switches next to each other. Make it clear which ones need a restart. Try one switch at a time and make sure turning one off leaves the others alone.

Module settings show up in route logs. Don't put passwords, tokens or personal info in them. If somebody reports a slowdown, compare the same setup with your module on and off. A theme shares the UI process, so the UI's CPU usage alone won't tell you what your theme costs.

If your theme has a `sticker.png`, that switch comes with it. For your own controls, add `settings` to `module.json` and run `python3 catalog.py` again. [Here's how to declare controls](https://wiki.firestar.link/testing/usage/zerog/#give-your-module-a-settings-section). Galaxy saves the choices. Your module has to do something with them.

## What about an actual port or a Panda change?

Use the exporter from your StarPilot checkout. Give it the commit you started from and the commit with your changes. Use a new output folder. If the Intrepid port was the last commit and the destination folder was empty, you would run

```sh
python3 openpilot/starpilot/galaxy/zerog_source.py export HEAD^ HEAD ../ZeroG/modules/dodge-intrepid
python3 openpilot/starpilot/galaxy/zerog_source.py compose HEAD^ ../ZeroG/modules/dodge-intrepid --output review.patch
```

The exporter mirrors your changed files under `files/`, records deletions and saves the exact StarPilot base in `module.json`. Read the patch. Fill in what the port does, which cars you've actually tested and what still doesn't work. Then rebuild your catalog like you did for the sound.

[The Intrepid](modules/dodge-intrepid) is a working example of a native port. Look in `files/opendbc_repo/opendbc/car/`. It registers its own platform and loads a vehicle interface. It still only runs in Dashcam Mode.

### Why does mine say Track compatibility?

That's what you get if you just run the exporter. You can see what would conflict with a StarPilot update without running the port on your comma.

If you want to install it from your own repo, open `module.json`. Keep the `base` and `requires` the exporter wrote. Set `experimental` to `true`. Add a `port` object with these three fields.

| Field | What goes there |
| --- | --- |
| `platforms` | A list of the exact platform IDs your interface registers. On the Intrepid that's `DODGE_INTREPID_2003`. |
| `dashcam` | `true` if every interface in the list runs in Dashcam Mode. The installer checks each one. |
| `firmware` | Use `{}` if the car runs on the Panda firmware that ships with StarPilot. Otherwise put the build results here. |

Keep the files you actually changed. You can include the car interface, controller, DBCs and supported native headers. Check [the installer](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/software/zerog_native.py) for the exact paths. Don't include deleted files, build scripts or binaries.

If your changes go beyond those folders, [build a system package](#what-if-i-changed-half-of-starpilot).

### What if I changed a file all the cars use?

Start with the exporter above. Keep the full file in the same folder under `files/`. The exporter puts the original Git blob ID in `requires`. If you copy files over by hand, you need to do that part too. From the StarPilot checkout, run `git rev-parse COMMIT:PATH` with your base commit and the file's path from the top of the repo.

These shared files can go in an experimental port.

- `openpilot/selfdrive/car/card.py`
- `openpilot/selfdrive/controls/controlsd.py` and `openpilot/selfdrive/controls/plannerd.py`
- Existing Python files directly in `openpilot/selfdrive/controls/lib/` with lowercase names starting with a letter
- `openpilot/selfdrive/selfdrived/selfdrived.py`

**These files load for every car while the port is active.** Listing the cars you support doesn't limit where the code runs. Check the platform in your code and leave everything else alone. Try another car in replay before you ship it. Keep the normal `main()` entry point for each process.

### What can I change at Panda startup?

Include the full `panda/board/main.c` from your base with your additions. Start at `current_board->init();` in `main()` and stay above the `// init to SILENT and can silent` comment. Keep every original line in order. Don't let your editor reformat the rest of the file.

You need a new firmware build even if that's the only file you touched. Leave the bootstub, transport, watchdog and safety setup alone. ZeroG checks the source layout and hashes. It can't tell whether the lines you added are safe.

### If the port needs different Panda firmware

Use a clean StarPilot checkout at the exact commit in `base`, with the same build tools as the device. Run this from that checkout, replacing the path and choosing the profiles you support.

```sh
python3 -m openpilot.starpilot.galaxy.zerog_source firmware ../ZeroG/modules/YOUR_MODULE_ID panda_h7
```

Use `panda_h7` for a C3X or C4 and `panda` or `panda_paired` for a C3. List all the profiles you need on the same line, including any extra boards and wake settings. Copy the JSON it prints into `port.firmware`. Run `python3 catalog.py` in the module repo and commit the updated catalog with your changes.

The comma builds it again and compares the hashes. If yours don't match, check the base, the compiler and the files you published. Don't change the hashes to get around a failed build. A matching build tells you what you built. You still have to test the car.

Connect directly to Galaxy while parked. Check the repo owner and the files before you confirm. The developer's Python runs during installation. If the port includes firmware, keep the car off and the comma powered through the restart. Test on a bench you can recover. Safe Mode can disable a module, but a failed flash may need hardware recovery.

When StarPilot changes, export against the new base, test it again and bump the version. If you want it to show up for everybody, send us the repo, branch, version, platform IDs and what you tested. We pick each package separately for Browse.

## We changed more than one thing. Now what?

Keep your source folders separate while you're working on them. Run these commands from the StarPilot checkout you want to support. Replace the names in angle brackets with your paths.

```sh
python3 -m openpilot.starpilot.galaxy.zerog_source stage HEAD <folder-one> <folder-two> --output ../review
```

Pick a new folder outside the checkout. You'll get a separate copy of StarPilot with both sets of changes. Your own edits stay put. If the same line changed twice, fix the files it names and try again. Even a clean merge can leave you with two messages using the same field number. The schema check catches that too.

For a complete local build, use `build` in place of `stage`, add `--trust-source` and pick a new destination. Do this on a disposable builder with the StarPilot toolchain and no keys or accounts. Read the changes first. SCons runs code from that checkout. A successful build still needs testing. It doesn't turn the whole checkout into something Galaxy will install.

### Put the port together

Make a small metadata file with `id`, `name`, `author`, `version` and `description`. Keep the full source files in your working module folders. Each folder needs its own `module.json` with the full `base` commit. Use one folder or several.

```sh
python3 -m openpilot.starpilot.galaxy.zerog_source pack-port <folder-one> <folder-two> \
  --metadata <metadata-file> --platform <PLATFORM_ID> --dashcam \
  --output ../ZeroG/modules/<module-id>
```

Leave `--dashcam` on for a dashcam port. Repeat `--platform` for each car. If you changed Panda, add `--profile` for each board you support. The tool combines the files, records the originals, builds the requested images and writes one new module. Run `python3 catalog.py` in your ZeroG repo and check what you're about to publish. If you've got files outside the car folders, check the system package instructions below before you take anything out.

A port can carry JSON and CSV data with its vehicle code, plus TOML. Use `opendbc_repo/opendbc/car/`, `opendbc_repo/opendbc/dbc/` or put data directly in `openpilot/starpilot/car/<brand>/`. Read the files relative to your code. Test the actual value your controller sees, another vehicle that shouldn't change and the original values after you uninstall it.

### What if I changed half of StarPilot?

Add `--system` to the same `pack-port` command. You can put the car, its messages, shared libraries, parameters, manager, services and UI in one package. You still only upload the files you changed. The comma builds the rest from its copy of StarPilot. You get 32 MiB for a system package, including the pictures.

### What if I only changed the UI?

Leave off `--platform` and `--dashcam`. Keep `--system`. You don't have to pick a car just to change a menu. Galaxy still asks for full system access. If all you want is a color change, [StarBoard](#make-a-starboard-theme) is a lot quicker.

You can include PNGs and JPEGs under `openpilot/selfdrive/assets/`, `openpilot/starpilot/ui/` and `openpilot/starpilot/galaxy/web/assets/`. Stick to one frame, 4 megapixels, 4096 pixels on either side and 6 MiB per file. Put new WAVs in `openpilot/selfdrive/assets/sounds/` or Galaxy's web assets. Use 48 kHz mono, 16-bit PCM, up to 10 seconds. Give the file its own name and leave the built-in alerts alone.

Changing Galaxy's home screen icon? Keep `id`, `scope` and `start_url` set to `./` in `manifest.webmanifest`. Point the icons at files in `./assets/`.

### My Galaxy page needs to talk to Python

If it's a switch, slider or list, put it in [your module settings](#where-do-the-toggles-go). If you need a button to actually do something, add `openpilot/starpilot/galaxy/module_api.py` to your system package. Give it a function named `handle(action, data)`. Return a dict Galaxy can send back as JSON.

From your page, POST to `./api/zerog/module` with `Content-Type: application/json`. Send your module `id`, the `action` and a `data` object. Only accept actions you wrote. Check the fields before using them.

You have to be parked, signed in and connected directly to Galaxy. It works once your package has finished starting. Each tap starts a new worker. It gets 10 seconds. Don't keep state in a Python global. Leave Galaxy's server alone.

### What if my car needs a new Panda safety mode?

If the car uses a mode that's already in StarPilot, skip this part.

1. Look at `SafetyModel` in `opendbc_repo/opendbc/car/car.capnp` on the exact commit you're using. Append your name in lower camel case with the next number. Keep the other entries exactly as they are. Don't assume the number you used on an old branch is still free.
2. Under `opendbc_repo/opendbc/safety/`, add `modes/<name>.h` with `<name>_hooks` and `tests/test_<name>.py`. Use lowercase with underscores for the filenames. Include that test even if you used `--runtime-only`. Keep the shared headers and existing tests out of your module.
3. Have the interface select the new mode. Add `--safety-mode <name>` to `pack-port` along with `--system`, the vehicle's `--platform` and the right `--profile` for the board. ZeroG adds the registration to both builds.

The new mode has to start disarmed. At least one of the cars you listed has to use it. Test the actual hardware and flags, what gets sent, what gets blocked and what happens when messages stop coming in. A firmware hash only tells you the builds match.

### What if the same car uses two different buses?

Use a system package. You can add one car mode in `panda/board/main.c` right before the default case. The first flag has to be present. You can check the other flags with `&& GET_FLAG(...)` or rule one out with `&& !GET_FLAG(...)`. The matching configuration uses `CAN_MODE_OBD_CAN2`. Everything else in that case uses `CAN_MODE_NORMAL`.

[Check the exact layout in check_board](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/software/zerog_system.py) before you start. Keep the relay, heartbeat, silent mode and fallback behavior intact. Test both routes, including what happens with no flags set. Build twice on the same commit and compare the hashes.

### Before you publish a system package

Started on an older version? Use the commit you actually started with. ZeroG checks whether StarPilot moved `selfdrive`, `starpilot`, `common`, `system` or `cereal` under `openpilot/`. Look at `relocated` in the report. If both sides changed the same lines, you still have to put your changes back into the current file. If the file's gone, find out where that code lives now.

Panda puts the StarPilot commit in the firmware. Even if all we changed was the UI, build your package again on the new commit. Run it twice on the same checkout. You should get the same firmware hash both times.

If your branch includes tests, add `--runtime-only` to the `export` command. Check the `developmentOnly` list it prints. Tests, diagnostic tools, docs and editor files stay in your repo. Run them there. The comma runs StarPilot's own safety checks.

Run `stage` first. Check the merged files, especially if you started on an older branch. Make sure the functions you import still exist, your message fields have their own numbers and manager still confirms a successful startup. Put your switches in your module's settings.

Use `--profile` for each board if you changed Panda or a header shared with Panda. If the car needs a different bus on some hardware, [check the system package rules](#what-if-the-same-car-uses-two-different-buses). [Check the source rules here](https://github.com/StarPilotHQ/StarPilot/blob/testing/openpilot/starpilot/software/zerog_system.py). The launcher, updater, recovery code, Panda transport and bootloader stay with StarPilot.

Run `python3 catalog.py --starpilot ../StarPilot` from your ZeroG repo. Point it at the exact checkout you used. A system package needs format 5. Registering a new safety mode needs format 6. Older clients won't load that catalog, including the other packages in it.

Try it on a bench. Connect directly to Galaxy and leave at least 6 GiB free. Keep it powered and parked through the build and restart. Check that your changes actually load, then disable the package, restart and check again. A failed startup can roll back the build. It can't undo something your code already did to somebody's data.

If you hit something ZeroG can't do, open a ticket in [Discord](https://firestar.link/discord). Tell us what you tried, which version and commit you're on, what stopped it and how we can reproduce it. Leave private code and device details out.

## What if it won't start?

Try **Safe Mode** on the error screen. When you exit Safe Mode, everything stays off. Turn your packages back on one at a time. If a source went missing, add it again. You can still uninstall what you downloaded.

You'll only see **Recover ZeroG** if the package list is broken and you're connected directly in Safe Mode. That starts you over with an empty list and saves the old one on the comma.

[Safe Mode and recovery](https://wiki.firestar.link/testing/usage/zerog/#stuck-at-the-logo-or-looking-at-a-traceback) · [Vehicle ports and Panda](https://wiki.firestar.link/testing/usage/zerog-ports/)
