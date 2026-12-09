"""SF5 league top-30 record trivia ("the Japanese single-season record for X is Y's Z"), shown when a top-30 list
opens. Original: $85:DE45 clears the box map, draws line 2 then dispatches on $02D0 (category * 2) to 14 routines
($85:DEA9..) that draw 16x16 glyph-code word lists with `$87:CD90` from the trivia sheet LZ 0x0D0000 (BG3 2bpp,
loaded only for this box). English: the sheet becomes an 8x16 font (cell = top tile t, bottom t+$10, t in an even
tile row) and $85:DE4C jumps to new code in free space that draws byte strings with `$87:CDD1` (top row, then
bottom row: byte | $EE, $EE = $2000). Space is tile $E0, the box's clear tile.
"""
from fa import cells

SHEET = 0x0D0000
HOOK = 0x2DE4C   # LDA #$E101 / LDX #$9288 / JSL $87:CD90 / LDA $02D0 (13 bytes) -> LDA $02D0 / JML new
HOOK_OLD = bytes.fromhex("a9 01 e1 a2 88 92 22 90 cd 87 ad d0 02")
CDD1 = bytes.fromhex("22 d1 cd 87")
BLANK = 0xE0
# One entry per $02D0 / 2: lines 1.. of the box (24 cells wide, rows 6, 10, 14, 18, 22).
RECORDS = [
    ["Japan pro season record", "for batting average:", "Randy Bass (Hanshin)", ".389"],
    ["Japan pro season record", "for home runs:", "Sadaharu Oh (Giants)", "55 HR"],
    ["Japan pro season record", "for RBI:", "Makoto Kozuru (Shochiku)", "161 RBI"],
    ["Japan pro season record", "for stolen bases:", "Yutaka Fukumoto (Hankyu)", "106 SB"],
    ["Japan pro season record", "for hits:", "Ichiro (Orix)", "210 hits"],
    ["Japan pro season record", "for doubles:", "K. Yamauchi (Mainichi)", "47 doubles"],
    ["Japan pro season record", "for triples:", "Masayasu Kaneda (Osaka)", "18 triples"],
    ["Japan pro season record", "for ERA:", "Hideo Fujimoto (Giants)", "0.73"],
    ["Japan pro season record", "for games pitched:", "K. Inao (Nishitetsu)", "78 games"],
    ["Japan pro season record", "for wins:", "Victor Starffin (Giants)", "and K. Inao (Nishitetsu)",
     "42 wins"],
    ["Japan pro season record", "for saves:", "Genji Kaku (Chunichi)", "37 saves"],
    ["Japan pro season record", "for complete games:", "Akira Bessho (Nankai)", "47 complete games"],
    ["Japan pro season record", "for innings pitched:", "Yasuo Hayashi (Asahi)", "541 1/3 innings"],
    ["Japan pro season record", "for strikeouts:", "Yutaka Enatsu (Hanshin)", "401 strikeouts"],
]
WIDTH = 24


def charmap():
    """{char: top tile}: the characters used, in order, on even tile rows (tile $E0 kept blank)."""
    chars = sorted({c for rec in RECORDS for line in rec for c in line} - {" "})
    slots = [t for t in range(0x100) if not (t >> 4) & 1 and t != BLANK]
    assert len(chars) <= len(slots)
    return {" ": BLANK, **dict(zip(chars, slots))}


def put_shadowed(b, t, cell):
    """A 16-row cell at tile t (top) / t+$10 (bottom): ink 1, shadow 3 right and below, as the Japanese glyphs."""
    ink = {(x, y) for y, row in enumerate(cell) for x, p in enumerate(row) if p == "#"}
    for half in (0, 1):
        off = (t + 16 * half) * 16
        for y in range(8):
            lo = hi = 0
            for x in range(8):
                p = (x, 8 * half + y)
                v = 1 if p in ink else 3 if {(x - 1, p[1]), (x, p[1] - 1)} & ink else 0
                lo |= (v & 1) << (7 - x)
                hi |= (v >> 1) << (7 - x)
            b[off + 2 * y], b[off + 2 * y + 1] = lo, hi


def edits(orig):
    def sheet(b):
        b[:] = bytes(len(b))
        for c, t in charmap().items():
            if c != " ":
                put_shadowed(b, t, cells(c)[0])
    return {SHEET: [sheet]}


def apply(rom, orig, space):
    assert orig[HOOK:HOOK + len(HOOK_OLD)] == HOOK_OLD
    cmap = charmap()
    base = space.take(0x1000)
    bank = 0x80 | (base >> 15)
    addr = lambda off: 0x8000 | (off & 0x7FFF)
    # layout: dispatch (TAX / JMP (table,X)), table, routines, strings
    code = bytearray(b"\xaa\x7c") + (addr(base + 4)).to_bytes(2, "little")
    table_at = len(code)
    code += bytes(2 * len(RECORDS))
    strs, fixups = bytearray(), []
    for k, rec in enumerate(RECORDS):
        code[table_at + 2 * k:table_at + 2 * k + 2] = addr(base + len(code)).to_bytes(2, "little")
        for i, line in enumerate(rec):
            assert len(line) <= WIDTH, line
            pos = 0x9188 + 0x100 * i
            for half in (0, 0x10):
                fixups.append(len(code) + 1)
                code += b"\xa9" + len(strs).to_bytes(2, "little")
                code += b"\xa2" + (pos + 4 * half).to_bytes(2, "little") + CDD1
                strs += bytes([len(line)]) + bytes(cmap[c] + half for c in line)
        code += b"\x6b"
    for f in fixups:
        rel = int.from_bytes(code[f:f + 2], "little")
        code[f:f + 2] = addr(base + len(code) + rel).to_bytes(2, "little")
    data = code + strs
    assert len(data) <= 0x1000
    rom[base:base + len(data)] = data
    rom[HOOK:HOOK + 7] = bytes.fromhex("ad d0 02 5c") + addr(base).to_bytes(2, "little") + bytes([bank])
    rom[HOOK + 7:HOOK + len(HOOK_OLD)] = b"\xea" * (len(HOOK_OLD) - 7)
