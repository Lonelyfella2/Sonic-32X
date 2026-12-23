#!/usr/bin/env lua

-- Sonic 1 Purish Engine - Sega 32X build.
-- Assembles the engine (68000 + SH-2 code, both with AS) into s1purish.32x
-- and s1purish.debug.32x.

local common = require "build_tools.lua.common"

local message, abort = common.build_rom("sonic", "s1purish", "", "-p=FF", false, "https://github.com/sonicretro/s1disasm")

if message then
	exit_code = false
end

if abort then
	os.exit(exit_code, true)
end

-- Buld DEBUG ROM
message, abort = common.build_rom("sonic", "s1purish.debug", "-D __DEBUG__ -OLIST sonic.debug.lst", "-p=FF", false, "https://github.com/sonicretro/s1disasm")

if message then
	exit_code = false
end

if abort then
	os.exit(exit_code, true)
end

-- Append symbol table to the ROM.
local extra_tools = common.find_tools("debug symbol generator", "https://github.com/vladikcomper/md-modules", "https://github.com/sonicretro/s1disasm", "convsym")
if not extra_tools then
	os.exit(false)
end
os.execute(extra_tools.convsym .. " sonic.lst s1purish.bin -input as_lst -range 0 FFFFFF -exclude -filter \"z[A-Z].+\" -a")
os.execute(extra_tools.convsym .. " sonic.debug.lst s1purish.debug.bin -input as_lst -range 0 FFFFFF -exclude -filter \"z[A-Z].+\" -a")

-- 32X: the banded backgrounds (32X/sh2/<zone>_bg.bin) go at
-- Mars_<zone>Background_Off ($180000 up, see 32X/Equates.asm), past the 1MB
-- of ROM the 68000 can see; only the SH-2 reads them.
local function append_at(rom, offset, path)
	local f = assert(io.open(rom, "rb")); local d = f:read("a"); f:close()
	local g = assert(io.open(path, "rb")); local extra = g:read("a"); g:close()
	if #d > offset then error(rom .. " is past " .. string.format("$%X", offset) .. ": move the Mars_*Background_Off equates") end
	f = assert(io.open(rom, "wb")); f:write(d, string.rep("\255", offset - #d), extra); f:close()
end
-- The other banded backgrounds follow (offsets: Mars_*Background_Off).
for _, rom in ipairs({"s1purish.bin", "s1purish.debug.bin"}) do
	append_at(rom, 0x124000, "artunc/Sonic (line 1).bin")	-- Mars_SonicLine1Art_Off (32X/tools/make_super_line1.py)
	append_at(rom, 0x130000, "artunc/Super Sonic (line 1).bin")	-- Mars_SuperSonicLine1Art_Off
	append_at(rom, 0x13C000, "32X/sh2/emerald_ss.bin")	-- Mars_SSEmeralds_Off (32X/tools/import_emeralds.py)
	append_at(rom, 0x150000, "artunc/Super Sonic.bin")	-- Mars_SuperSonicArt_Off
	append_at(rom, 0x160000, "artunc/Giant Ring.unc")	-- Mars_GiantRingArt_Off
	append_at(rom, 0x164000, "artunc/Giant Ring Flash.unc")	-- Mars_GiantRingFlash_Off
	append_at(rom, 0x168000, "32X/sh2/sega_bg.bin")	-- Mars_SEGABackground_Off
	append_at(rom, 0x180000, "32X/sh2/syz_bg.bin")
	append_at(rom, 0x18C000, "32X/sh2/sbz_bg.bin")
	append_at(rom, 0x1A8000, "32X/sh2/slz_bg.bin")
	append_at(rom, 0x1B4000, "32X/sh2/sbz3_bg.bin")
	append_at(rom, 0x1D4000, "32X/sh2/fz_bg.bin")
	-- (sega_bg sits in the gap at 0x168000 so the ROM stays under 2MB: SRAM is at $200000)
end

-- Correct the ROM's header with a proper checksum and end-of-ROM value.
-- The 32X boot ROM checks this checksum, so it must be right.
common.fix_header("s1purish.bin")
common.fix_header("s1purish.debug.bin")

-- 32X ROMs use the .32x extension so emulators start them in 32X mode.
os.remove("s1purish.32x")
os.remove("s1purish.debug.32x")
os.rename("s1purish.bin", "s1purish.32x")
os.rename("s1purish.debug.bin", "s1purish.debug.32x")

os.exit(exit_code, false)
