local n=0
local seen={}
emu.addMemoryCallback(function(a,v)
  if n<400 then
    local st=emu.getState()
    local pc=st["cpu.pc"] or 0
    n=n+1
    L.log(string.format("read rom %06X val %02X pc=%04X hl=%04X de=%04X bc=%04X a=%02X sp=%04X f=%d", a,v,pc, st["cpu.h"]*256+st["cpu.l"], st["cpu.d"]*256+st["cpu.e"], st["cpu.b"]*256+st["cpu.c"], st["cpu.a"], st["cpu.sp"], f or 0))
  end
end, emu.callbackType.read, 0x78000, 0x7BFFF, emu.cpuType.gameboy, emu.memType.gbPrgRom)
