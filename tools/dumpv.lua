local function grab(mt,a0,n) local t={} for a=a0,a0+n-1 do t[#t+1]=string.char(emu.read(a,mt)) end return table.concat(t) end
L.on_frame(function(f)
  if f==(DUMP_AT or 300) then
    L.write_file("vram.bin",grab(emu.memType.gbVideoRam,0,0x4000))
    L.write_file("wram.bin",grab(emu.memType.gbWorkRam,0,0x8000))
    L.log("dumped")
  end
end)
