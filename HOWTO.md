# Make your own ZeroG module

Say you want StarPilot to play a sad trombone every time you engage. I'm probably not putting that in StarPilot. You can put it in ZeroG.

Using an AI agent? [Point it here](ZEROG_AGENT.md) and tell it what you want to build.

## Start with one sound

1. Fork [this repo](https://github.com/firestar5683/ZeroG) and clone **your fork**. Leave the repo name as `ZeroG` if you want people to add it with just your username.
2. Keep `catalog.py` and `modules/sad-trombone`. Delete the other example folders from your copy. Change `Firestar’s Workshop` in `catalog.py` to whatever you want to call your repo.
3. Rename `sad-trombone` to `my-chime`. Replace `files/engage.wav` with your sound. Keep the filename. Use a mono, 48 kHz, 16-bit PCM WAV, three seconds max.
4. Edit `modules/my-chime/module.json`. Here's the whole file for this example.

```json
{
  "id": "my-chime",
  "name": "My Chime",
  "version": "1.0.0",
  "author": "your-username",
  "description": "Plays my chime when you engage."
}
```

The folder and `id` have to match. Keep that ID when you update it or people will end up with two different modules.

From the top of your repo, run

```sh
python3 catalog.py
git status --short
```

That first command writes `zerog.json`. It's the file Galaxy reads to see what's in your repo. Commit it **and** the files you changed, then push. Don't hand edit the hashes. If you change one byte in the WAV and forget to rerun the script, ZeroG will refuse to install it.

Your repo should look like this.

```text
catalog.py
zerog.json
modules/
  my-chime/
    module.json
    files/
      engage.wav
```

## Try it before you post it

Park, open **Galaxy → ZeroG → Sources**, pick GitHub or GitLab and type `your-username/main`. If your repo is named something else, use `your-username/repo-name@main`. Use your actual branch name. The repo has to be public.

Open your module. Check the owner, the files and the version. Install it, disable it and make sure you get your old sound back. If somebody else forks your repo they can leave your name in the author field. Check who's actually hosting it before you install anything.

For the next change, bump `version` to `1.0.1`, add a sentence in `notes` saying what you fixed, run `python3 catalog.py` again and push both changes. In **Sources**, tap **Check for updates**. Open **Updates** and try upgrading the copy you already installed. A fresh install won't tell you if you broke the upgrade.

## Want a few people to try it first?

Keep the working version on `main`. Put your test version on a branch called `beta` and have them add `your-username/beta` in Galaxy. Under **Browse**, turn on **Show betas**. Disable the old copy before trying the other branch if they both change the same thing.

You can also put `"channel": "beta"` in one module's `module.json`. Versions like `1.1.0-beta.1` count as betas too. When you're ready, publish `1.1.0` on your normal branch and remove the beta field. Don't reuse the same version number.

If something's still a little sketchy, put `"experimental": true` in the manifest and explain why in `notes`. That's a separate warning. You can have an experimental module on either channel. Run `python3 catalog.py` and commit the new index with your changes.

Open your module and tap **Share package**. The other person can paste the link in **Add source**. It points to that specific copy. If you've pushed again and they can't find that revision, send a fresh link.

## What else can I put in files/?

- **A theme.** Copy [theme.json](modules/crayon-catastrophe/files/theme.json). Try changing the text color first. Colors are `#RRGGBBAA`. The last two digits are opacity. Check both `compact` and `large`. If you want a sticker, add a transparent 768 × 256 RGBA PNG named `sticker.png` next to it.
- **A car for the vehicle picker.** Create `vehicle.json` with `{"make":"Example","model":"Demo","year":2003,"mode":"dashcam"}`. Select it in Vehicle Settings and restart. That registers the car for manual selection only. It doesn't add steering, cruise or automatic detection.
- **Pictures.** Put a JPG or PNG in `files/pictures/` and add `"pictures": ["pictures/my-car.jpg"]` to `module.json`. You can also use `["sticker.png"]` like I did. Keep each preview under 1 MiB.
- **A vehicle restriction.** Set `"vehicles"` to a list of exact StarPilot platform IDs. Leave it out if the module works on everything. Don't use the marketing name here.

Keep separate things separate. Somebody might actually like your theme and hate your sound. Give them two folders and let them pick. Only one enabled module can own the same file at a time.

## What about an actual port or a Panda change?

Use the exporter from your StarPilot checkout. Give it the commit you started from and the commit with your changes. For example, if your port is the last commit and your ZeroG repo is next to StarPilot, run

```sh
python3 openpilot/starpilot/galaxy/zerog_source.py export HEAD^ HEAD ../ZeroG/modules/my-port
python3 openpilot/starpilot/galaxy/zerog_source.py compose HEAD^ ../ZeroG/modules/my-port --output review.patch
```

The exporter mirrors your changed files under `files/`, records deletions and saves the exact StarPilot base in `module.json`. Read the patch. Fill in what the port does, which cars you've actually tested and what still doesn't work. Then rebuild your catalog like you did for the sound.

[The Intrepid](modules/dodge-intrepid) is a working example of a native port. Look in `files/opendbc_repo/opendbc/car/`. It registers its own platform and loads a vehicle interface. It still only runs in Dashcam Mode.

An unlisted port shows up for source review. To get it into Browse for everybody, send me the repo, branch, version, platform IDs and what you tested. I have to approve that particular package and build. Other stuff in your repo stays out of the default list.

**Rebuild Panda** compiles the StarPilot Panda application on the comma and checks the port. It keeps the firmware that shipped with StarPilot. If you need a new Panda safety mode, that needs its own review and matching release.

If the port won't start, use **Safe Mode** on the error screen. The [testing wiki](https://wiki.firestar.link/testing/usage/zerog/) covers installation and recovery.
