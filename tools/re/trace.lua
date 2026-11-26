-- Reverse engineering probes for the emulator driver (tools/skill/emu.py --script tools/re/trace.lua).
-- Choose with --var, then read <out>/log.txt:
--   MODE="chars"    every Japanese character the text engine draws, with its ROM source address.  A screen that shows
--                   Japanese but logs nothing is drawn as a picture.
--   MODE="res"      every graphics resource load (record number + the 21 byte record)
--   MODE="vram"     who writes to VRAM range LO..HI (default 8000..9FFF): routine PC, caller chain, ROM bank
--   MODE="watch"    who writes to work RAM range LO..HI (C000..DFFF)
--   MODE="dump"     at frame AT: vram.bin (16 KB), oam.bin, wram.bin, ppu.txt (LCD registers and palettes)
-- Optional: --var FROM=frame --var TO=frame.  Addresses of another game (see probe.py):
--   GLYPH (default 0x4103), RES (0x0EC5), VWRITE (0x07DD, the instruction that stores a byte to VRAM), BANKVAR (0xC1A7)
local MODE = MODE or "chars"
local FROM, TO = FROM or 0, TO or 10 ^ 9
local GLYPH, RES, VWRITE, BANKVAR = GLYPH or 0x4103, RES or 0x0EC5, VWRITE or 0x07DD, BANKVAR or 0xC1A7

-- note: emu.memType.gbMemory reads back 0 for work RAM in this Mesen build; read the RAM types directly
local function wram(a) return emu.read(a - 0xC000, emu.memType.gbWorkRam) end
local function any(a) if a >= 0xFF80 then return emu.read(a - 0xFF80, emu.memType.gbHighRam) end return wram(a) end
local function active() return L.frame >= FROM and L.frame <= TO end
local function on(kind, lo, hi, fn)
  emu.addMemoryCallback(L.safe(fn), emu.callbackType[kind], lo, hi, emu.cpuType.gameboy, emu.memType.gbMemory)
end
local seen, lines = {}, 0
local function once(key, text)
  if not seen[key] and lines < 2000 then seen[key] = true; lines = lines + 1; L.log("f" .. L.frame .. " " .. text) end
end
local function stack(st, n)
  local s = {}
  for i = 0, n - 1 do
    local a = st["cpu.sp"] + 2 * i
    s[#s + 1] = string.format("%02X%02X", any(a + 1), any(a))
  end
  return table.concat(s, " ")
end

if MODE == "chars" then
  on("exec", GLYPH, GLYPH, function()
    if not active() then return end
    local st = emu.getState()
    local b, c = st["cpu.b"], st["cpu.c"]
    if b >= 0x81 and b <= 0x9F and not (b == 0x81 and c == 0x40) and not (b >= 0x85 and b <= 0x87) then
      local de = st["cpu.d"] * 256 + st["cpu.e"]
      once(string.format("%d:%d", wram(0xCF2B), de), string.format("%02X:%04X char %02X%02X", wram(0xCF2B), de, b, c))
    end
  end)
elseif MODE == "res" then
  on("exec", RES, RES, function()
    if not active() then return end
    local st = emu.getState()
    local t = {}
    for i = 0, 20 do t[#t + 1] = string.format("%02X", wram(0xCA48 + i)) end
    once(string.format("%d:%d", wram(0xCA46), wram(0xCA45)),
         string.format("resource %02X set %d record %s", wram(0xCA46), wram(0xCA45), table.concat(t, " ")))
  end)
elseif MODE == "vram" then
  local lo, hi = LO or 0x8000, HI or 0x9FFF
  on("exec", VWRITE, VWRITE, function()
    if not active() then return end
    local st = emu.getState()
    local hl = st["cpu.h"] * 256 + st["cpu.l"]
    if hl < lo or hl > hi then return end
    local chain = stack(st, 6)
    once(chain .. ":" .. wram(BANKVAR), string.format("to %04X value %02X vbk %s bank %02X de %02X%02X stack %s", hl, st["cpu.c"],
         tostring(st["ppu.cgbVramBank"]), wram(BANKVAR), st["cpu.d"], st["cpu.e"], chain))
  end)
elseif MODE == "watch" then
  on("write", LO or 0xC000, HI or 0xC000, function(a, v)
    if not active() then return end
    local st = emu.getState()
    once(string.format("%d:%d:%d", st["cpu.pc"], a, v), string.format("[%04X]=%02X pc %04X bank %02X hl %02X%02X de %02X%02X", a, v,
         st["cpu.pc"], wram(BANKVAR), st["cpu.h"], st["cpu.l"], st["cpu.d"], st["cpu.e"]))
  end)
elseif MODE == "dump" then
  local function grab(mt, n) local t = {} for a = 0, n - 1 do t[#t + 1] = string.char(emu.read(a, mt)) end return table.concat(t) end
  L.on_frame(function(f)
    if f ~= (AT or 600) then return end
    L.write_file("vram.bin", grab(emu.memType.gbVideoRam, 0x4000))
    L.write_file("oam.bin", grab(emu.memType.gbSpriteRam, 0xA0))
    L.write_file("wram.bin", grab(emu.memType.gbWorkRam, 0x8000))
    local keys = {}
    for k, v in pairs(emu.getState()) do if k:find("^ppu") then keys[#keys + 1] = k .. "=" .. tostring(v) end end
    table.sort(keys)
    L.write_file("ppu.txt", table.concat(keys, "\n"))
    L.log("dumped frame " .. f)
  end)
end
