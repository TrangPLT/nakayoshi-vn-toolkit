local names={}
for k,v in pairs(emu.memType) do if k:lower():find("gb") and not k:lower():find("gba") then names[#names+1]=k end end
table.sort(names)
L.log("memtypes: "..table.concat(names,","))
local function grab(mt,n) local t={} for a=0,n-1 do t[#t+1]=string.char(emu.read(a,mt)) end return table.concat(t) end
L.on_frame(function(f)
  if f==(DUMP_AT or 300) then
    L.write_file("vram.bin",grab(emu.memType.gbVideoRam,0x4000))
    L.write_file("wram.bin",grab(emu.memType.gbWorkRam,0x8000))
    L.log("dumped")
  end
end)
