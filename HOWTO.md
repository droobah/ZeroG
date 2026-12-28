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

An unlisted port shows up for source review. To get it into Browse for everybody, send us the repo, branch, version, platform IDs and what you tested. We have to approve that particular package and build. Other stuff in your repo stays out of the default list.

**Rebuild Panda** compiles the StarPilot Panda application on the comma and checks the port. It keeps the firmware that shipped with StarPilot. If you need a new Panda safety mode, that needs its own review and matching release.

If the port won't start, use **Safe Mode** on the error screen. The [testing wiki](https://wiki.firestar.link/testing/usage/zerog/) covers installation and recovery.
