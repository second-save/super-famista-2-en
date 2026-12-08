-- SF3: screenshot each umpire banner ~12 frames after its draw code runs (first time per banner): banner_<pc>.png.
-- Sites = the first LDA #string of each banner (games/sf3/gfx.py BANNERS), as $04:xxxx CPU addresses.
local sites = {0x848C5E, 0x848CB3, 0x848D1A, 0x848D3E, 0x848D62, 0x848D86, 0x84AB6E, 0x84ABAD, 0x84ABEC}
local due, seen = {}, {}
for _, pc in ipairs(sites) do
  L.on_exec(pc, pc, function()
    if not seen[pc] then
      seen[pc] = true
      due[#due + 1] = {L.frame + 12, string.format("banner_%06X.png", pc)}
      L.log(string.format("banner %06X f%d", pc, L.frame))
    end
  end)
end
L.on_frame(function(n)
  for i = #due, 1, -1 do
    if n >= due[i][1] then
      L.shot(due[i][2])
      table.remove(due, i)
    end
  end
end)
