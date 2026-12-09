-- From frame FROM on, every frame: write byte VAL at WRAM address ADDR (24-bit, $7E/$7F): --var FROM=3000 --var ADDR=0x7E0580 --var VAL=5
-- (UNTIL: last frame, optional). SF5 post-game: state work/sf5/en/fa2/s016000.mss + FROM=100 UNTIL=101 ADDR=0x7E0410 VAL=3.
local mem = emu.memType.snesMemory
L.on_frame(function(f)
  if f >= FROM and (UNTIL == nil or f <= UNTIL) then emu.write(ADDR, VAL, mem) end
end)
