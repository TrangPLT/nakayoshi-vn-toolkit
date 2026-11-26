-- full walk route; when the hijacked dialogue (page 1) is on screen, take over the pad:
-- A (next page), wait for the Yes/No line to be typed, then right / left, screenshot each time
local function rd(a) return emu.read(a - 0xC000, emu.memType.gbWorkRam) end
local edges, prev, st, t0 = 0, 0, 0, 0
local pad, padn = nil, 0
emu.addEventCallback(function()
  if pad then
    emu.setInput(padn > 0 and pad or {}, 0)
    if padn > 0 then padn = padn - 1 end
  end
end, emu.eventType.inputPolled)
local function press(b, n) pad = pad or {}; pad = b; padn = n end
L.on_frame(function(f)
  local init = rd(0xCEE7)
  if f > 4400 and prev == 0 and init == 1 then edges = edges + 1 end
  prev = init
  if st == 0 then
    if edges >= 1 and init == 1 and rd(0xCF10) >= 100 then st = 1; t0 = f; pad = {}; L.log("page 1 typed at "..f) end
  elseif st == 1 and f == t0 + 30 then press({ a = true }, 6); st = 2
  elseif st == 2 and f == t0 + 900 then L.shot("c0.png"); press({ right = true }, 8); st = 3
  elseif st == 3 and f == t0 + 960 then L.shot("c1.png"); press({ left = true }, 8); st = 4
  elseif st == 4 and f == t0 + 1020 then L.shot("c2.png"); press({ right = true }, 8); st = 5
  elseif st == 5 and f == t0 + 1080 then L.shot("c3.png"); L.finish(0) end
end)
