# Fonts

- Spleen 8x16 (`tools/fonts/spleen-8x16.bdf`, BSD-2, `tools/fonts/LICENSE-spleen`): graphics text (menus, headers,
  banners), drawn at build time.
- Name font (`tools/namefont.py`): own 6-row proportional capitals, names and small labels.
- Title logo: Avenir Next Condensed Heavy Italic (macOS system font), rendered once by `tools/make_logo_sf1.py`
  into `games/sf1/logo.bin`. Only the 256x128 pixel image ships; the font file is not in the repo or the patch.
