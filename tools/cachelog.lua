local function rd(a) return emu.read(a - 0xC000, emu.memType.gbWorkRam) end
L.on_frame(function(f)
  if f % 30 == 0 and f > 3000 then
    local used = 0
    for e = 0, 95 do
      local a = 0xCE63 + 2 * e
      if rd(a) ~= 0 or rd(a + 1) ~= 0 then used = used + 1 end
    end
    L.log(string.format("f%d CF7A=%d CF7B=%02X used=%d CF27=%d CF26=%d", f, rd(0xCF7A), rd(0xCF7B), used, rd(0xCF27), rd(0xCF26)))
  end
end)
