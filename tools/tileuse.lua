-- Is a tile id free?  Every frame, count map cells that show tiles LO..HI (default 54-57) of VRAM bank 0 / 1:
--   bg  = visible area of the background map, win = window map rows 0-17 (columns 0-19)
-- STALE lines = a screen shows one of these tiles although the dialogue text code wrote it last (patched ROM only;
-- the summary counts them as stale-refs, the writes of the text code as text-writes).
-- Logs dialogue state (C1BE != 0 = text box open, CF7A) for each frame with a reference, one screenshot per new case,
-- and every distinct writer (PC, bank) of those tile bytes.  Run it on the ORIGINAL ROM (or with --var SKIPTEXT=true
-- on a patched ROM: window rows 1-4 columns 17-18 are then the text itself and are not counted).
local LO, HI = LO or 0x54, HI or 0x57
local function vr(a) return emu.read(a, emu.memType.gbVideoRam) end
local function wr(a) return emu.read(a - 0xC000, emu.memType.gbWorkRam) end
local seen, count, dlg, shots = {}, {}, 0, 0
-- DIRTY: which candidate tiles were last written by the dialogue text code (bank 1, 4D10-50FF) rather than by the game
local dirty, ndirty, ntext = {}, 0, 0
local function scan(kind, map, col0, row0, cols, rows)
  local hit = {}
  for r = 0, rows - 1 do
    for c = 0, cols - 1 do
      local a = map + ((row0 + r) % 32) * 32 + (col0 + c) % 32
      local id = vr(a)
      if id >= LO and id <= HI then
        local bank = (vr(a + 0x2000) >> 3) & 1
        local own = SKIPTEXT and kind == "win" and r >= 1 and r <= 4 and (c == 17 or c == 18)
        if not own then
          hit[bank] = (hit[bank] or 0) + 1
          if dirty[bank * 256 + id] then
            ndirty = ndirty + 1
            if ndirty <= 40 then
              L.log(string.format("f%d STALE %s bank%d id %02X row %d col %d box=%d", L.frame, kind, bank, id, r, c,
                wr(0xC1BE) ~= 0 and 1 or 0))
              L.shot(string.format("stale%06d.png", L.frame))
            end
          end
        end
      end
    end
  end
  return hit
end
L.on_frame(function(f)
  local s = emu.getState()
  if not s["ppu.lcdEnabled"] then return end
  local box, mode = wr(0xC1BE), wr(0xCF7A)
  if box ~= 0 then dlg = dlg + 1 end
  if s["ppu.bgTileSelect"] then return end
  local bgmap = s["ppu.bgTilemapSelect"] and 0x1C00 or 0x1800
  local res = { bg = scan("bg", bgmap, s["ppu.scrollX"] // 8, s["ppu.scrollY"] // 8, 21, 19) }
  if box ~= 0 then res.win = scan("win", 0x1C00, 0, 0, 20, 6) end
  for kind, hit in pairs(res) do
    for bank, n in pairs(hit) do
      local key = string.format("%s bank%d box=%d mode=%d", kind, bank, box ~= 0 and 1 or 0, mode)
      count[key] = (count[key] or 0) + 1
      if not seen[key] or f - seen[key] > 600 then
        if shots < 60 then shots = shots + 1; L.shot(string.format("hit%06d.png", f)) end
        L.log(string.format("f%d %s cells=%d", f, key, n))
      end
      seen[key] = f
    end
  end
  if f % 1000 == 0 then
    local t = { "summary f" .. f .. " frames-with-box=" .. dlg .. " text-writes=" .. ntext .. " stale-refs=" .. ndirty }
    for k, v in pairs(count) do t[#t + 1] = k .. " frames=" .. v end
    L.log(table.concat(t, " | "))
  end
end)
local wseen = {}
emu.addMemoryCallback(L.safe(function(a, v)
  local s = emu.getState()
  local pc, sp = s["cpu.pc"], s["cpu.sp"]
  local function any(x) if x >= 0xFF80 then return emu.read(x - 0xFF80, emu.memType.gbHighRam) end return wr(x) end
  local ret = any(sp + 4) + 256 * any(sp + 5)                -- caller of 07CD (it pushes af and bc)
  local ours = (pc >= 0x4D10 and pc < 0x5100) or (pc == 0x07DE and ret >= 0x4D10 and ret < 0x5100)
  local k = (s["ppu.cgbVramBank"] & 1) * 256 + (a - 0x9000) // 16
  dirty[k] = ours or nil
  if ours then ntext = ntext + 1 end
  local key = string.format("pc=%04X vbk=%s box=%d", s["cpu.pc"], tostring(s["ppu.cgbVramBank"]), wr(0xC1BE) ~= 0 and 1 or 0)
  if not wseen[key] or L.frame - wseen[key] > 600 then L.log(string.format("f%d write %04X=%02X %s", L.frame, a, v, key)) end
  wseen[key] = L.frame
end), emu.callbackType.write, 0x9000 + 16 * LO, 0x9000 + 16 * HI + 15, emu.cpuType.gameboy, emu.memType.gbMemory)
