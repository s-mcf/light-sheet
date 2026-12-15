# Light sheet

Turns a phone into a light for portrait photos. Pick a white or a colour, it fills the screen, and the model holds the phone near their face. Double-tap to go back.

Install it from the hosted page: Share, then Add to Home Screen (iPhone), or Install (Android). It works offline after the first launch.

A web app can't set screen brightness, so turn that up by hand. Boost shows each colour as an HDR image, which can go brighter than normal white on HDR screens.

## Changing the colours

Colours live in `GELS` in `index.html`. Each one also needs a matching HDR image in `hdr/`:

1. Edit `whites` or `tints` in `tools/make_assets.py`.
2. Run `python3 tools/make_assets.py .` (needs Pillow and NumPy). It rewrites `hdr/` and `icons/`, and writes the new values to `cols.json`.
3. Copy those values into `GELS`, and update `FILES` and the `CACHE` version in `sw.js`.
