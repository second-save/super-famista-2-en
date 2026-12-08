-- Log every call of the SF1 LZ decompressor ($04:C5A3): source bank:addr, dest bank:addr, caller frame.
--   emu.py ROM --script tools/lua/lzlog.lua ...   -> log.txt lines "lz f<frame> src=BB:AAAA dst=DD:XXXX"
local seen = {}
L.on_exec(LZ_ENTRY or 0x04C5A3, LZ_ENTRY or 0x04C5A3, function()
  local s = emu.getState()
  local key = string.format("src=%02X:%04X dst=%02X:%04X", s["cpu.a"] & 0xFF, s["cpu.y"], s["cpu.dbr"], s["cpu.x"])
  if not seen[key] then
    seen[key] = true
    L.log(string.format("lz f%d %s", L.frame, key))
  end
end)
