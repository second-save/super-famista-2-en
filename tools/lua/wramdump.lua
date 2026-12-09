-- Dump WRAM ($7E0000-$7FFFFF) to wram_<frame>.bin at frame AT: --var AT=2600
local at = assert(AT, "set --var AT=<frame>")
L.on_frame(function(f)
  if f == at then L.dump_ram(string.format("wram_%06d.bin", f)) end
end)
