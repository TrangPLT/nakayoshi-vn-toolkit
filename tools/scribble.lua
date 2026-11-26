-- --var RANGES="0:40:4F,1:40:7F"  (bank:firstId:lastId, BG ids at 0x9000 base)
local ranges={}
for b,f,l in string.gmatch(RANGES or "", "(%d+):(%x+):(%x+)") do ranges[#ranges+1]={tonumber(b),tonumber(f,16),tonumber(l,16)} end
L.on_frame(function(fr)
  if fr>=(START or 30) then
    for _,r in ipairs(ranges) do
      for id=r[2],r[3] do
        local base=r[1]*0x2000+0x1000+id*16
        for i=0,15 do emu.write(base+i,0xFF,emu.memType.gbVideoRam) end
      end
    end
  end
end)
