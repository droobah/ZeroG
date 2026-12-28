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

## Try it before you post it

Park, open **Galaxy → ZeroG Store → Sources**, pick GitHub or GitLab and type `your-username/main`. If your repo is named something else, use `your-username/repo-name@main`. Use your actual branch name. The repo has to be public.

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

- **A theme.** Copy [theme.json](modules/crayon-catastrophe/files/theme.json). Try changing the text color first. Colors are `#RRGGBBAA`. The last two digits are opacity. Check both `compact` and `large`. If you want a sticker, add a transparent 768 × 256 RGBA PNG named `sticker.png` next to it.
- **Pictures.** Put a JPG or PNG in `files/pictures/` and add `"pictures": ["pictures/intrepid.jpg"]` to `module.json`. You can also use `["sticker.png"]` like we did. Keep each preview under 1 MiB.
- **A vehicle restriction.** Set `"vehicles"` to a list of exact StarPilot platform IDs. Leave it out if the module works on everything. Don't use the marketing name here.

Keep separate things separate. Somebody might actually like your theme and hate your sound. Give them two folders and let them pick. Only one enabled module can own the same file at a time.

## Where do the toggles go?

Open **Galaxy → Settings → ZeroG**. Every installed module gets its own section. Try turning off **Show sticker** under Crayon Catastrophe. You'll keep the colors.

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

[Installation and recovery on the testing wiki](https://wiki.firestar.link/testing/usage/zerog-ports/)
