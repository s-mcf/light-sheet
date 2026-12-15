# Light sheet

Turns a phone into a light for portrait photos. Pick a white or a colour, it fills the screen, and the model holds the phone near their face. Double-tap to go back.

Install it from the hosted page: Share, then Add to Home Screen (iPhone), or Install (Android). It works offline after the first launch.

A web app can't set screen brightness, so turn that up by hand. Boost shows each colour as HDR media, which can go brighter than normal white on HDR screens. Phones differ in which kind they accept, so "Test Boost on this phone" compares four methods and remembers the one you pick.

## Changing the colours

Colours live in `GELS` in `index.html`. Each one also needs matching HDR files in `hdr/`:

1. Edit `whites` or `tints` in `tools/make_assets.py`.
2. Run `python3 tools/make_assets.py .` (needs Pillow, NumPy and ffmpeg). It rewrites `hdr/` and `icons/`, and writes the new values to `cols.json`.
3. Copy those values into `GELS`, and update `FILES` and the `CACHE` version in `sw.js`.
