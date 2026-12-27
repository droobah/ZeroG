# Firestar’s Workshop

In StarPilot Galaxy, open **ZeroG → Sources** and enter **firestar5683/main** under GitHub. Pick a package and install it while parked.

| Package | What changes |
| --- | --- |
| [Crayon Catastrophe](modules/crayon-catastrophe) | A neon onroad palette, a sticker parade, a rainbow road and a sad trombone on engage. |
| [Dodge Intrepid Port](modules/dodge-intrepid) | A selectable 2003 Dodge Intrepid demo. Choose it in Vehicle Settings and restart for Dashcam Mode only. Return to Auto before removing. No control support. |
| [Sad Trombone](modules/sad-trombone) | Just the engage sound. Disable Crayon Catastrophe before enabling this one. |

![Crayon Catastrophe](modules/crayon-catastrophe/files/sticker.png)

## Publish your own source

1. Copy a module directory into your own public ZeroG repo. Match the folder name to its unique lowercase ID.
2. Edit the metadata and files. Bump the version whenever you change a published package.
3. Change the catalog name in `catalog.py`, run `python3 catalog.py`, and commit the resulting `zerog.json` with the module files.
4. Share `username/branch`, `owner/repo@branch`, or the HTTPS repository URL.

Themes use StarPilot palette and road/widget colors. Optional stickers are transparent 768 × 256 RGBA PNGs. Engage audio is mono 48 kHz PCM16 WAV up to three seconds. Vehicle registrations are manual dashcam profiles. ZeroG checks the size and SHA-256 of each installed file and pins downloads to a specific repository commit.

The artwork, car illustration and trombone are generated assets. The Intrepid demo does not claim vehicle compatibility.
