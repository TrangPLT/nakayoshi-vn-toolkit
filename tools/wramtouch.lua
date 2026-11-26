-- union of WRAM bytes that ever differ from the first snapshot (sampled every 20 frames)
local first, touched = nil, {}
local function snap() local t = {} for a = 0, 0x7FFF do t[a] = emu.read(a, emu.memType.gbWorkRam) end return t end
for a = 0, 0x7FFF do touched[a] = 0 end
L.on_frame(function(f)
  if f == 120 then first = snap() end
  if first and f % 20 == 0 and f > 120 then
    for a = 0, 0x7FFF do
      local v = emu.read(a, emu.memType.gbWorkRam)
      if v ~= first[a] then touched[a] = 1 end
    end
  end
  if f == (END_AT or 3000) then
    local t = {}
    for a = 0, 0x7FFF do t[#t + 1] = string.char(touched[a]) end
    L.write_file("touched.bin", table.concat(t))
    L.log("done")
  end
end)
