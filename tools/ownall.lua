L.on_frame(function(f)
  if f >= (OWN_AT or 1500) then
    for a = 0xCF7E, 0xCF9D do emu.write(a, 0xFF, emu.memType.gbMemory) end
  end
end)
