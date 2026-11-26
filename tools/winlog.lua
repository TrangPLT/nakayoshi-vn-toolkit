local function rd(a) return emu.read(a,emu.memType.gbVideoRam) end
local prev=""
L.on_frame(function(f)
  if f<200 then return end
  local m={}
  for r=0,3 do
    local row={}
    for c=0,19 do row[#row+1]=string.format("%02X",rd(0x1C00+r*32+c)) end
    m[#m+1]=table.concat(row,"")
  end
  local at={}
  for r=0,3 do
    local row={}
    for c=0,19 do row[#row+1]=string.format("%X",rd(0x3C00+r*32+c)) end
    at[#at+1]=table.concat(row,"")
  end
  local ink=0
  for i=0,511 do if rd(0x1600+i)~=0 and rd(0x1600+i)~=0xFF then ink=ink+1 end end
  local s=table.concat(m,"|").." "..table.concat(at,"|").." ink="..ink
  if s~=prev then L.log(string.format("f%d %s",f,s)) prev=s end
end)
