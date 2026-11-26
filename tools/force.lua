-- --var FORCE_AT=7000 --var FORCE_PC=0x2F6A [--var FORCE_CF9F=0] [--var FLAGS=1]
L.on_frame(function(f)
  if FLAGS and f >= FORCE_AT - 50 then
    for a = 0xCF7E, 0xCF9D do emu.write(a, 0xFF, emu.memType.gbMemory) end
  end
  if f == FORCE_AT then
    local st = emu.getState()
    st["cpu.pc"] = FORCE_PC
    if FORCE_CF9F then emu.write(0xCF9F, FORCE_CF9F, emu.memType.gbMemory) end
    emu.setState(st)
    L.log("forced pc")
  end
end)
