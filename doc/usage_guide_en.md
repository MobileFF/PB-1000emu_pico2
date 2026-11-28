# Usage Guide

This guide explains how to set up, start, and operate the PB-1000 emulator.

---

## 1. Initial Setup

### ROM Images

The emulator requires the original Casio PB-1000 ROM images to function. These are **not** provided with the project.

- `rom0.bin`: Internal ROM (6 KB, addresses 0x0000–0x17FF)
- `rom1.bin`: System ROM (32 KB, addresses 0x8000–0xFFFF, Bank 0)
- `charset.bin` (placed under `/roms/`, optional): glyph data used to render character codes as actual pixels in DRAW_CHAR mode. If missing, no error occurs, but characters drawn via DRAW_CHAR render as blank

### Directory Structure (SD Card / Flash)

```text
/                          # Pico internal flash root
├── main.py                # Entry point
├── pb1000.ini             # Global settings (optional)
└── roms/                  # Fallback ROM/RAM storage
    ├── rom0.bin
    └── rom1.bin

/sd/                       # SD card (recommended)
├── pb1000.ini             # Global settings override (optional)
├── rams/                  # Profile directories (boot selection & RAM save/load)
│   ├── default/           # "default" profile
│   │   ├── pb1000.ini     # Profile-specific settings (optional)
│   │   ├── rom0.bin       # Profile-specific ROM (optional)
│   │   ├── ram0.bin       # Saved standard RAM
│   │   ├── ram1.bin       # Saved expanded RAM1 (optional)
│   │   ├── ram2.bin       # Saved expanded RAM2 (Bank2, optional)
│   │   ├── ram3.bin       # Saved expanded RAM3 (Bank3, optional)
│   │   └── regs.json      # Saved CPU registers
│   └── bench/             # Additional profile example
├── disks/                 # Virtual FDD disk images
│   └── disk1.img
└── screenshots/           # Screenshot output
```

Configuration priority (low → high): flash `/pb1000.ini` → `/sd/pb1000.ini` → `<profile>/pb1000.ini`

---

## 2. Boot Flow

1. Power on the Pico 2.
2. The **profile selection UI** appears, listing subdirectories found under `/sd/rams/`.
   - Use Up/Down arrow keys or touch to select a profile, then press Enter/EXE to confirm.
     If there are more profiles than fit on screen, it scrolls automatically.
   - After a 30-second timeout the `default_profile` value is selected automatically.
   - **F1**: opens the BIOS-style setup menu (see below).
   - **F2**: enters PC Link mode, to work with the SD card's files from a PC (see below).
   - **F12**: after a confirmation prompt, exits to the MicroPython REPL without booting (see
     below).
   - Once a profile is confirmed, its name is saved as `default_profile` in `pb1000.ini`
     automatically (since 2026-10-16). The next boot's timeout auto-select and default cursor
     position always follow whichever profile was actually used last.
3. The selected profile's saved state is loaded automatically, and the PB-1000 LCD bezel appears.
4. If no state files are found, a cold boot (fresh start) is performed.

### BIOS-Style Setup Menu (F1)

Pressing **F1** on the profile selection screen opens a BIOS-style setup menu
(`mp/setup_menu.py`) that lets you edit `pb1000.ini` directly on the device's own screen. It
runs at the safest possible point — before any ROM/RAM loading or CPU startup — and is a
separate, independent menu from the EMULATOR MENU (Win+F7, only reachable while the emulator is
running).

1. **Pick a target file**: the internal flash's `/pb1000.ini`, the SD card's `/sd/pb1000.ini`
   (shown only if the SD card is mounted), or any RAM profile's `pb1000.ini`.
2. **Edit keys**: Up/Down selects a row, Enter edits it (bool keys toggle ON/OFF with Enter; enum
   keys cycle through choices with Enter or Left/Right; int/str keys open a numeric/text entry
   screen via Enter). BS clears that key's setting (unset = falls back to the default).
   - Only the more commonly-used keys are shown by default (toggle `Show ALL keys` to ON to see
     everything).
   - Flash-only keys — such as everything under `[hdmi]` (see [config_guide_en.md](config_guide_en.md)
     §1) — are hidden while editing an SD-card or per-profile ini, since they'd be ignored at
     load time anyway.
3. **Save & Exit (reset)**: writes the changes to the chosen ini file and, after a confirmation
   prompt, calls `machine.reset()` to reboot the device. The boot sequence that follows reads
   the new configuration from scratch.
4. **Discard & Back**: discards any changes and returns to the profile selection screen (a
   confirmation prompt appears if there are unsaved changes).

### F2: PC Link (Work With SD Card Files From a PC)

Pressing **F2** on the profile selection screen enters PC Link mode. With the SD card still in
the device, a PC-side GUI tool can then:

- **Disk images** (`.img` in `/sd/disks`, `/sd` and each profile folder): open one directly in
  the MD-100 Disk Image Utility and write it back to the device when that window is closed; also
  download, upload and delete.
- **Screenshots** (`/sd/screenshots`): PNG preview, download several at once, delete.
- **RAM profiles** (`/sd/rams/<profile>`): download, upload (as a new profile, or replacing an
  existing one) and delete whole profile folders.

**How to use it**

1. Press **F2** at the device's profile selection screen. The screen shows "PC LINK".
2. Connect the PC to the device's REPL serial port (the USB-C port on the default build; on
   `USE_PIO_USB=OFF` builds, a USB-serial adapter on UART0, which is slower). A Pico 2 W can
   also connect over WiFi (see below).
3. On the PC, start **Device Files (PC Link)** from `tools/launcher.py` (or run
   `tools/device_files_gui.py` directly), pick the port and press **Connect**.
4. Press **Finish** when done. The device returns to the profile selection screen, with any
   added or removed profiles reflected in the list. Pressing **ESC** on the device also returns.

The PC side needs pyserial (`pip install pyserial`). It can also be used from the command line,
e.g. `python tools/pc_link.py ls /sd/rams` (see `python tools/pc_link.py -h`).

Before connecting, close any other program using the same serial port (an `mpremote connect ...
run main.py` still running, a serial terminal, etc.). On Linux several programs can open the same
port at once, and the device's replies then get split between them, so the link cannot work
(Connect reports which programs are holding the port in that case).

**Connecting over WiFi (Pico 2 W only)**

On a Pico 2 W with `[wifi] ssid` and `password` set in `pb1000.ini` (the same settings NTP sync
uses; see the [Config Guide](config_guide_en.md)), entering the PC Link screen also joins WiFi, so
the PC can connect without a USB cable (the serial port keeps working at the same time).

1. The PC Link screen shows the progress, e.g. `WiFi: connecting to <SSID>... 5s`, and once
   connected two lines: `WiFi: 192.168.x.x:8100` and `PIN: 1234`. Connecting can take from a few
   seconds to over ten (getting an IP address may take a while right after power-on); if it has
   not connected after 45 seconds, `WiFi: could not connect (...)` is shown.
2. In Device Files, type the IP address shown on the screen (e.g. `192.168.1.125`) into the
   **Port / WiFi** box, press **Connect**, then enter the **PIN** (4 digits) from the screen.
3. Addresses that connected successfully are remembered and listed next time as e.g.
   `WiFi: 192.168.1.125` (the 5 most recent, saved in `~/.pb1000_device_files.json`).

- The PIN changes every time F2 is pressed, and a wrong PIN is refused. One PC can be connected at
  a time.
- The `WiFi: pb1000.local` entry connects by the device's name (mDNS). Some PC environments cannot
  resolve that name (e.g. the Linux environment on ChromeOS); "cannot resolve pb1000.local" is then
  shown before the PIN is asked for. Type the IP address instead.
- From the command line: `python tools/pc_link.py --port 192.168.1.125 --pin 1234 ls /sd/rams`
  (without `--pin` you are prompted for it). pyserial is not needed for WiFi-only use.
- Leaving the PC Link screen (Finish / ESC) also disconnects WiFi.
- The PIN only restricts who can connect; the traffic is not encrypted. Use it on a network you
  trust.

This mode is only available before the emulator starts (before any ROM/RAM loading or CPU
startup), so it can never change a disk image or RAM profile while the emulator is using it.
Uploads replace the original file only after the whole file has arrived intact, so a failed
upload leaves the original untouched.

### F12: Exit to REPL (Development/Recovery)

Pressing **F12** on the profile selection screen brings up a confirmation prompt; choosing Yes
safely aborts `main.py`'s execution and returns to the MicroPython REPL (no ROM/RAM loading or
CPU startup happens at all).

This is a development/recovery shortcut. Since `main.py` auto-runs on every boot, a bug lurking
later in boot or in the interactive loop could freeze or crash there and block REPL access
entirely — recovery would then require a full wipe via BOOTSEL mode + `flash_nuke.uf2`. F12
provides an "escape hatch" that's always safe to use as long as you can still reach this screen
(before any ROM/RAM loading or CPU startup).

---

## 3. Keyboard Operation

### Special Function Keys

| PC Key | Function | Notes |
| :--- | :--- | :--- |
| **NumLock** | Reset | Hardware reset (PC = 0x0000) |
| **F11** | Save State | Save RAM and registers to the current profile |
| **PrintScreen** | Screenshot | Save LCD content to `/sd/screenshots/` as `.pbm` |
| **Win (GUI) + F7** | Emulator Menu | Open the runtime settings menu |
| **Win (GUI) + F6** | Disk Swap | Switch the virtual FDD disk image |
| **Win (GUI) + Esc** | Quit Emulator | Return to MicroPython REPL (via the UART REPL wired to GP0/GP1 — see the [Hardware Guide](hardware_guide_en.md)) |
| **Esc** | BREAK | Stop a BASIC program / clear error |
| **Enter** | EXE | Execute command |
| **Backspace** | BS | Erase character |
| **Insert** | INS | Toggle insert mode |
| **Arrow keys** | Cursor move | ↑↓←→ (auto-repeat when held) |
| **Alt (L/R)** | Shift | PB-1000 Shift key |
| **F1 – F4** | TK13 – TK16 | Function keys |

### Key Mapping

The emulator maps USB HID scancodes to the PB-1000 13×12 key matrix.

- Letters and digits: direct mapping
- Symbols: mapped to PB-1000 equivalents (e.g. PC `Shift+2` → PB-1000 `"`)
- **LCKEY / MENU / CAL**: mapped to F5 / F6 / F7 respectively
- Full mapping tables are in `mp/keymap.py`; see `doc/keymap_guide_en.md` for how to customize

### Cursor Key Auto-Repeat

Holding an arrow key triggers automatic cursor movement after an initial delay of approximately 400 ms. The emulator synthesises release/re-press cycles against the ROM's KEY_INT ISR to produce the repeat effect.

### Bluetooth Keyboards (Pico 2 W only)

On a Raspberry Pi Pico 2 W you can use Bluetooth keyboards (both BLE and Bluetooth Classic).
The plain Pico 2 and the RP2350-PiZero have no radio chip and cannot. Keys map the same way as on a
USB keyboard.

- **Pairing**: choose Win+F7 → **Bluetooth** → **Pair New Keyboard**, then put the keyboard in pairing
  mode. If a passkey (6 digits) or PIN (4 digits) appears on the screen, type it on the keyboard and
  press Enter. Pairing ends after 3 minutes without a keyboard (ESC on a USB keyboard cancels). A
  connected Bluetooth keyboard is disconnected while pairing.
- **Reconnecting**: a paired keyboard connects by itself after boot when you press a key. No new
  pairing is needed.
- **How many**: up to 4 keyboards are remembered (in `/bt_keyboards.json` on the Pico's flash); one is
  connected at a time. Pairing a 5th forgets the oldest.
- **Removing**: Win+F7 → **Bluetooth** → **Remove (keyboard name)**.
- **If you pair the keyboard again from its own side**: some keyboards use a new address every time
  they are paired, so a new pairing replaces any remembered keyboard with the same name.
- **Without a USB keyboard**: set `pair_on_boot = true` in the `[bluetooth]` section of `pb1000.ini`.
  The pairing screen then opens at the end of boot when no remembered keyboard is connected (it
  closes as soon as a remembered keyboard connects). See the [Configuration Guide](config_guide_en.md).
- Bluetooth Classic keyboards are found only if their Class of Device says "keyboard".

---

## 4. Touch Interface and FuncKeyBar

### Touch Panel (TK1–TK16)

The PB-1000's 16-key touch panel is emulated via the LCD touchscreen.

- Tapping the LCD display area (192×32 pixel region) fires the corresponding touch key (TK1–TK16).
- The LCD area is divided into a 4×4 grid for touch coordinate mapping.
- This hit-test area always uses the physical touch pad's fixed height (32 dots × `scale`),
  regardless of `[display] lcd_height = 64` (extended mode) — the real hardware has no touch
  pad covering the extended rows, so the hit-test area does not grow with it.

### FuncKeyBar

A bar showing LCKEY, MENU, CAL and CALC keys is permanently displayed at the bottom of the screen. Tapping the bar fires the corresponding key. Its on-screen position is computed automatically from `[display] lcd_height` and `scale`.

### Touch Panel Calibration (XPT2046)

The XPT2046 touch controller chip may need axis swap/invert and pixel-offset tuning per LCD
module, since the touch film is mounted differently on each panel. Adjust these in the
`[touch]` section of `pb1000.ini`.

- `swap_xy` / `x_inv` / `y_inv`: swap the X/Y touch axes and/or invert each axis. Built-in
  defaults are `swap_xy=true, x_inv=false, y_inv=false` for ILI9341 and
  `swap_xy=true, x_inv=true, y_inv=true` for ST7796. These are read only from the
  internal-flash `/pb1000.ini` (and `/roms/pb1000.ini`) at boot, before the SD card is
  mounted, so SD-card or per-profile ini files cannot override them.
- `x_offset` / `y_offset` (for the LCD touch area) and `funckey_x_offset` /
  `funckey_y_offset` (for the FuncKeyBar): pixel-space coordinate correction. These can be
  overridden from the SD card or a per-profile ini as well.
- Settings for ILI9341 and ST7796 can coexist in the same `[touch]` section: prefix a key
  with `ili9341.` or `st7796.` to scope it to whichever driver is active via
  `[display] driver` (e.g. `st7796.y_offset = -4`). An unprefixed key applies to either
  driver unless overridden by a driver-scoped one.
- See the comments in `pb1000.ini` for each item's built-in default and example usage.

---

## 5. Emulator Menu (Win + F7)

Opens a settings menu that pauses the main loop. Changes take effect immediately. It's organized
as a hierarchy of four categories — Toggles / Storage / Display / System — see
`emulator_menu_guide_en.md` for the full item-by-item reference and usage notes.

---

## 6. Serial Features

> [!NOTE]
> This section used to also cover **Serial Console** (detecting characters on the PB-1000 LCD
> and outputting them in real time over the console UART, GP4/GP5; toggled via `[keyboard]
> enable_uart_kbd`), removed on 2026-08-22. The UART keyboard input feature (typing PB-1000
> keys from a serial terminal), which shared the same GP4/GP5 UART1, was removed at the same
> time. RS-232C (PIO UART, GP6/GP13) below is unrelated to that removal and remains available.

### RS-232C (PIO UART)

Emulates the PB-1000's RS-232C interface using a PIO software UART (default GP6 TX / GP13 RX).

- Connected to MMIO addresses 0x0C00–0x0C03 (SIO registers).
- TX/RX pins are changeable via `[rs232c] tx_pin`/`rx_pin` in `pb1000.ini` (default GP6/GP13).
- Baud rate is configured via `[rs232c] baudrate` in `pb1000.ini` (default 9600 bps).
- Toggle it in the F1 boot-time setup menu (`[rs232c] enable`); it takes effect after saving
  and the resulting MCU reboot.
- Receiving an EOF byte (0x1A) automatically issues a BREAK.

---

## 7. Joystick

Supports a direct-wired joystick (active-LOW with PULL_UP inputs).

| Button | Default Pin | Default PB-1000 Key |
| :--- | :--- | :--- |
| UP | GP18 | Cursor Up |
| DOWN | GP19 | Cursor Down |
| LEFT | GP20 | Cursor Left |
| RIGHT | GP21 | Cursor Right |
| FIRE1 | GP26 | EXE |
| FIRE2 | GP27 | SHIFT |

- Key mapping can be changed in the `[joystick]` section of `pb1000.ini`.
- Toggle it in the F1 boot-time setup menu (`[joystick] enable`); it takes effect after saving
  and the resulting MCU reboot.
- Pin assignments can be changed by editing `JoystickInputManager.DEFAULT_PIN_MAP` in `mp/main_input_joystick.py`.

### Specifying a key mapping

`[joystick]`'s `key_up`/`key_down`/`key_left`/`key_right`/`key_fire1`/`key_fire2` each accept
either of the following:

- **A name**: `exe`, `ans`, `shift`, `up`, `down`, `left`, `right`, `bs`, `ins`, `brk`,
  `newall`, `menu`, `cal`, `cls`, `kana`, `space`, `caps`, `eng`, `stop`, `func`,
  `contr.`, `in`, `out`, `calc`, `memo`, `memo in`, `lckey`, `f1`-`f4`, `tk1`-`tk16`,
  `a`-`z`, `0`-`9` (covers essentially every PB-1000 special key)
- **A raw coordinate**: `row,col` (e.g. `10,4`)

### Assigning a key to a 2-button combo (`[joystick_combo]`)

You can define a key that only fires when two or more buttons are held down together.

```ini
[joystick_combo]
fire1+fire2 = exe   ; FIRE1+FIRE2 held together = EXE
up+fire1    = brk   ; Up+FIRE1 held together = BREAK
```

- Button names are `up`, `down`, `left`, `right`, `fire1`, `fire2`, joined with `+`.
- A combo covering more buttons takes priority (e.g. if `up+fire1+fire2` is also defined,
  holding all three fires that combo instead of the smaller `up+fire1` one).
- While a combo is active, the individual button mappings it covers (`key_fire1`, etc.) don't
  fire on their own.

---

## 8. State Management

### Save State (F11)

Press **F11** to save the current session state to the active profile directory.

- `ram0.bin`: Standard RAM (8 KB)
- `ram1.bin`: Expanded RAM1 (when enabled)
- `ram2.bin` / `ram3.bin`: Expanded RAM2 / RAM3 (Bank2 / Bank3, when enabled)
- `regs.json`: CPU registers (PC, flags, general-purpose registers)
- `color_vram.bin`: Color VRAM (VDP, 192x64 = 12,288 B; only saved when the program actually
  uses VDP)

### RAM Save (Emulator Menu)

**RAM Save** saves a snapshot set independently of the profile.

- Target directory: `/sd/rams/<folder name>/`

To load a saved snapshot back, use **System > Reboot Emulator (MCU)** and pick it again at the
boot-time profile picker (see Auto-Load below) — the EMULATOR MENU's old **RAM Load** item was
removed on 2026-08-22 in favor of this single, unified path.

### Auto-Load

On startup, the emulator loads the state files from the selected profile directory
automatically. If no files are present, a cold boot is performed. **This does not reset the
CPU — execution resumes from the exact PC/registers that were saved.**

> [!NOTE]
> In earlier versions, Auto-Load alone stayed conservative — restoring RAM contents only and
> always resetting to PC=0x0000 — specifically to avoid an unattended boot (the profile picker
> timing out with nobody at the keyboard) getting stuck resuming a bad/inconsistent save with no
> way to reach the menu. It's now unified into a single full-resume behavior. As a safety net for
> the unattended case, a separate mechanism still exists: within the first 1.5 seconds of the
> main loop, if the CPU comes up stuck sleeping with KEY_INT disabled, it force-resets (the
> "Startup sleep detected" guard in `mp/main.py`).

---

## 9. Screenshots

Press **PrintScreen**, or use **VRAM Save** in the emulator menu, to capture the emulated
PB-1000 screen (192×32 or 192×64, monochrome VRAM + colour VRAM). Both trigger the same
underlying routine (`_do_vram_save()`), so the result is identical either way.

- Location: `/sd/screenshots/` (falls back to `/screenshots/` if the SD card is not mounted)
- Files saved (each with a `YYYYMMDD_HHMMSS` timestamp suffix):
  - `vram_<timestamp>.bin` / `.pbm`: raw monochrome VRAM data / PBM image
  - `edtop_<timestamp>.bin`: raw EDTOP buffer data
  - `color_vram_<timestamp>.bin` / `.ppm`: colour VRAM (VDP) data / PPM image, only when VDP is enabled

To capture the **entire physical screen**, including the bezel and function key bar, use
**Full Capture** in the emulator menu instead (see below).

### Full-Screen Capture (Full Capture)

**Full Capture** in the emulator menu saves the entire physical display (e.g. 320×240 or
480×320) — bezel, PB-1000 screen, and function key bar included — as a single PNG image.

- Location: `/sd/screenshots/full_<timestamp>.png` (same directory as VRAM Save)
- This does not read the screen back over SPI; it recomposes the full image in software
  from the emulator's own VRAM, bezel layout, and function key bar image. As a result, any
  transient status message shown briefly after a keypress is not captured.
- Sped up on 2026-10-18 without changing the output (`mp/emulator_menu_capture.py`): the
  actual PB-1000 screen content only ever accounts for a small fraction of the total output
  pixels (around 10% at the default settings); the rest (the bezel's rings, the function key
  bar's background/borders) is either a flat color or a simple pattern that only depends on
  column position, so those are now drawn with bulk range assignments instead of a
  per-pixel Python loop.
- The function key bar portion was consistently missing its key labels (only the fills
  and border showed up), including through the speedup above. Fixed on 2026-10-19 --
  the bar now shows the same labels as the real function key bar.

---

## 10. Configuration File (pb1000.ini)

Behaviour can be customised with an INI configuration file. For a complete
reference of every section and key (default values, whether it can be
overridden from the SD card or a per-profile ini, etc.), see
**[config_guide_en.md](config_guide_en.md)**.

```ini
[display]
driver   = ILI9341          ; ILI9341 (320x240) or ST7796 (480x320)
scale    = 1.5               ; on-screen magnification (ILI9341=1.5, ST7796=2.0 recommended)
lcd_height = 32              ; 32=original / 64=extended mode
rotation = 0                ; 0=normal / 180=upside down (match how the board is mounted)

[touch]
ili9341.y_offset = -10      ; driver-scoped key prefix (see §4 and config_guide_en.md §9)

[disk]
enabled  = true
path     = /sd/disks/disk1.img
```

See the comments in `pb1000.ini` and [config_guide_en.md](config_guide_en.md)
for what each key means, its default value, and usage examples.

| Bits | 7–5 | 4–2 | 1–0 |
| --- | --- | --- | --- |
| Content | R (3 bit) | G (3 bit) | B (2 bit) |

Typical values: `0` = black, `255` = white, `180` (0xB4) = bluish grey, `7` = blue

---

## 11. HDMI Mirror Output (Optional)

Connecting a second Raspberry Pi Pico 2 plus an HDMI output addon (e.g. PICO-HDMI-PLUS) lets you
mirror the main unit's screen to an HDMI monitor in real time. Has no effect if you don't have
the addon. See [hardware_guide_en.md](hardware_guide_en.md) §9 for wiring and
[config_guide_en.md](config_guide_en.md) §14 for the settings.

**Enabling it**: set `[hdmi] enable = true` in `pb1000.ini`, or toggle it from the boot-time F1
setup menu. Takes effect after saving and an MCU reboot (there is no runtime toggle).

**LCD and HDMI are exclusive outputs.** While HDMI is enabled, nothing is drawn to the physical
LCD (or its status bar) at all — the following are shown exclusively on HDMI instead:

- The game screen (PB-1000's LCD VRAM / the Color VRAM extension) and the bezel
- The boot-time RAM profile picker
- The EMULATOR MENU

On the HDMI side, the game screen, bezel, menu, and profile picker are each centered as
independent layers, so switching between these differently-sized screens never causes them to
drift out of position relative to each other.

> [!NOTE]
> For how to obtain/build the receiver firmware, see the independent project
> [`hdmi_bridge_receiver`](https://github.com/MobileFF/hdmi_bridge_receiver).

---

## 12. Always-On Clock (Optional)

While the emulator is running, the current time can be shown continuously in the top-right
corner of the screen. Enable it with `[overlay] show_clock = true` in `pb1000.ini` (off by
default). See [config_guide_en.md](config_guide_en.md) §15 for details.

This clock reads **`TIME$`/`DATE$` directly from PB-1000's own system variable RAM**, so it
always matches what `PRINT TIME$` would show from BASIC — including when NTP isn't used, or the
program has changed `TIME$` directly. It redraws once per second, in the margin above the bezel
(never overlapping the game screen or FuncKeyBar). Not shown when `[hdmi] enable = true`, per
§11's exclusivity policy. It is only ever shown once the emulator has fully finished starting up
(including NTP sync, if `[ntp] enable=true`) — there used to also be a separate boot-time clock
(reading the Pico's own RTC, since the CPU isn't stepping yet during boot), but it was removed on
2026-10-18 since showing a clock before NTP sync had even run was close to meaningless.

---

## 13. Always-On Memory Usage Display (Optional)

While the emulator is running, the Pico 2's free heap can be shown continuously at the
**top-center** of the screen (on DVI output: the second line at the top-right, just below the
always-on clock). Enable it with `[overlay] show_mem_free = true` in `pb1000.ini`
(off by default). See [config_guide_en.md](config_guide_en.md) §15 for details.

Same mechanism as the always-on clock above (runtime-only, redraws once per second), but a
separate feature with a different position and content. No `gc.collect()` is called before
reading the value, so it shows the actual free-memory pressure/fragmentation happening in real
time. On narrower screens, enabling this together with the always-on clock can put the top-right
and top-center text close together or overlapping (on DVI output it uses a separate line from
the clock, so the two never overlap). Not shown when `[hdmi] enable = true`, per
§11's exclusivity policy.
