L.on_frame(function(f)
  if f >= (OWN_AT or 1500) then
    for a = 0xCF7E, 0xCF9D do emu.write(a, 0xFF, emu.memType.gbMemory) end
  end
  if f >= (PICK_AT or 2000) and f < (PICK_END or 2900) then emu.write(0xCF9F, RECIPE or 0, emu.memType.gbMemory) end
end)
