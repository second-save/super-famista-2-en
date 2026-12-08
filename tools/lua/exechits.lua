-- Count how often EXEC (24-bit address) runs: logs "hits f<frame> n=<count>" every EVERY frames (default 60).
--   emu.py ROM --script tools/lua/exechits.lua --var EXEC=0x05B313 [--var EVERY=30]
local n, every = 0, EVERY or 60
L.on_exec(EXEC, EXEC, function() n = n + 1 end)
L.on_frame(function(f)
  if f % every == 0 then L.log(string.format("hits f%d n=%d", f, n)) end
end)
