local n=0
local lastpc=-1
emu.addMemoryCallback(function(a,v)
  if n<1500 then
    local st=emu.getState()
    local pc=st["cpu.pc"] or 0
    n=n+1
    L.log(string.format("%06X %02X pc=%04X hl=%04X de=%04X bc=%04X a=%02X", a,v,pc, st["cpu.h"]*256+st["cpu.l"], st["cpu.d"]*256+st["cpu.e"], st["cpu.b"]*256+st["cpu.c"], st["cpu.a"]))
  end
end, emu.callbackType.read, 0x28000, 0x2BFFF, emu.cpuType.gameboy, emu.memType.gbPrgRom)
