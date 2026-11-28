# Development Guide

This guide is intended for developers who want to understand the internal architecture of the PB-1000 emulator or contribute to its development.

---

## 1. System Architecture

The emulator uses a hybrid C/Python architecture to balance performance and flexibility.

- **CPU Core (C)**: `hd61700.c` handles HD61700 instruction decoding, register management, and basic timing at maximum execution speed.
- **MicroPython Framework**: High-level system logic, peripheral emulation, and the main loop are implemented in MicroPython.
- **C-Module Bridge**: Custom MicroPython C modules expose CPU control and peripheral functions to Python.

---

## 2. Directory Structure

```text
src/
  hd61700.c / .h          # CPU emulation core
  modhd61700.c            # hd61700 MicroPython module
  lcd_controller.c / .h   # C-accelerated LCD rendering
  modlcd_controller.c     # lcd_c MicroPython module
  usb_host_core.c / .h    # USB host driver core
  modusb_host.c           # usb_host MicroPython module
  moddotds64.c            # dotds64 MicroPython module (64-dot display fix fast path)
  micropython.cmake       # Build system configuration

mp/
  boot.py                 # Pre-boot GPIO init (runs before main.py)
  main.py                 # Entry point
  draw_text.py            # Shared LCD text-drawing helper, used across the whole
                           # boot/menu UI family. Imported at main.py's top level, so
                           # it's resident before anything else needs it -- everyone
                           # downstream imports it for free (see module docstring)
  pb1000.py               # PB1000System class (multiple-inherits PB1000FDDMixin / PB1000StateIOMixin)
  pb1000_fdd.py           # Virtual-FDD code (split out of pb1000.py 2026-08-22 to fight compile-time heap fragmentation)
  pb1000_state_io.py      # save_state()/load_state() and the hook registry (same split)
  display_init.py         # Early display/SD/touch bring-up -- split out of pb1000.py
                           # (only the part needed before the profile picker).
                           # main_boot.py imports it at module level; pb1000.py itself
                           # is a deferred import inside create_system()
  lcd_controller_c.py     # Python wrapper for lcd_c module
  main_boot.py            # Boot and initialisation
  main_input_keyboard.py  # Keyboard input manager (split out of the former main_input.py --
                           # the biggest single compile in main.py's Step 8b)
  main_input_touch.py     # Touch panel input manager (same split)
  main_input_joystick.py  # Joystick input manager (same split; only imported when [joystick] enable=true)
  main_input_cursor.py    # Cursor-key repeat manager (same split)
  main_runtime.py         # CPU execution loop helpers
  main_actions.py         # Screenshots, save-state, disk swap
  main_cleanup.py         # Shutdown and memory dump
  emulator_menu.py        # Win+F7 runtime menu (menu engine itself -- 583 lines)
  emulator_menu_ram.py    # RAM Save UI (split out to keep menu compile cost low; RAM Load removed 2026-08-22)
  emulator_menu_capture.py # VRAM Save / Full Capture (same reason)
  emulator_menu_debug.py  # Hook Status / CPU Status (same reason)
  emulator_menu_display_actions.py # Display category handlers (same reason)
  emulator_menu_system_actions.py  # System category's Reset/Reboot/NEW ALL/speed settings (same reason)
  emulator_menu_bt.py     # Bluetooth category and pairing screen (Pico 2 W)
  funckey_bar.py          # On-screen function key bar
  boot_session.py         # Profile selection UI
  boot_status.py          # Boot status overlay (boot-time only -- [overlay])
  clock_overlay.py        # Always-on clock (runtime only -- [overlay] show_clock; reads TIME$/DATE$ directly)
  mem_overlay.py          # Always-on free-heap readout (runtime only -- [overlay] show_mem_free)
  config.py               # pb1000.ini loading
  pio_uart.py             # PIO software UART (RS-232C)
  keymap.py / keymap.map  # Keyboard mapping tables (keymap.map is generated from tools/keymap_editor.py's JSON)
  ili9341.py              # ILI9341 TFT driver (320x240)
  st7796.py               # ST7796 TFT driver (480x320)
  xpt2046.py              # XPT2046 touch panel controller driver
  sdcard.py               # SD card SPI driver
  disk_select_ui.py       # Virtual FDD disk image selection UI
  fdd_storage.py          # Virtual FDD storage backend
  md100_link.py           # Virtual FDD (MD-100) command/data protocol
  md100_volume.py         # MD-100 disk file-system layer
  ntp_sync.py             # NTP time sync over WiFi
  bt_keyboard.py          # Bluetooth keyboard (BLE and Classic) connections and pairing records (Pico 2 W)
  debug.py                # REPL CPU/register debug helpers
  ext/                    # Extension API modules (auto-loaded)

hardware/
  pb1000_emulator.kicad_sch
```

---

## 3. C Module Reference

### `hd61700` module (`src/modhd61700.c`)

The central module for CPU control and all peripheral I/O.

| Function | Description |
| --- | --- |
| `reset(debug)` | Reset the CPU (optionally enable debug flags) |
| `execute(cycles, stop_pc)` | Execute up to `cycles` CPU cycles |
| `get_pc()` / `set_pc(addr)` | Read/write the program counter |
| `get_reg(idx)` / `set_reg(idx, val)` | Read/write a general-purpose register (integer index) |
| `get_reg8(idx)` / `set_reg8(idx, val)` | Read/write an 8-bit special register. idx: 0=PE, 1=PD, 2=IB, 3=UA, 4=IA, 5=IE, 6=TM, 7=reserved |
| `get_reg16(idx)` / `set_reg16(idx, val)` | Read/write a 16-bit register. idx: 0=IX, 1=IY, 2=IZ, 3=US, 4=SS, 5=KY |
| `get_sreg(idx)` / `set_sreg(idx, val)` | Read/write a status register |
| `set_registers(bytes)` | Restore the full register set at once (used for save-state) |
| `load_rom(slot, data)` | Load a ROM binary into the specified slot (0=internal ROM, 1=expansion ROM) |
| `load_ram(slot, data)` | Load a RAM binary into the specified slot (0=main RAM, 1..3=expansion RAM banks) |
| `read_mem(addr)` / `write_mem(addr, val)` | Single-shot memory access at any address (debugging) |
| `get_ram_view()` / `get_bank_view(n)` / `get_exp_ram_view()` / `get_ext_work_view()` | Zero-copy `bytearray` views onto the corresponding static buffers |
| `set_has_exp_ram(bool)` | Tell the CPU core whether Bank 1 is present (legacy name) |
| `set_bank_present(bank, bool)` | Tell the CPU core whether Bank 1..3 is present. Once called, subsequent `reset()` calls no longer run the fixed-path auto-detect (`detect_all_banks()`) |
| `is_sleeping()` | Return whether the CPU is currently in SLP (sleep) state |
| `set_port_callbacks(read_fn, write_fn)` | Register port I/O callbacks |
| `set_mem_callbacks(read_fn, write_fn)` | Register memory access callbacks |
| `set_lcd_char_callback(fn)` | Register LCD character detection callback |
| `set_call_hook(addr, fn)` | Register a subroutine hook at an address |
| `clear_call_hook(addr)` | Remove a subroutine hook |
| `set_call_hook_enabled(addr, bool)` | Enable or disable a hook without removing it |
| `set_mem_write_hook(addr, fn)` | Register a memory write hook (see §6.1) |
| `clear_mem_write_hook(addr)` | Remove a memory write hook |
| `set_mem_write_hook_enabled(addr, bool)` | Enable or disable a memory write hook |
| `set_uart_repl_enabled(bool)` | Enable/disable only the RX interrupt of the native UART0 REPL on GP0/GP1 (`irq_set_enabled()` only -- never re-registers the exclusive IRQ handler). Does not affect output (print()/REPL TX) |
| `set_port_direct(tx, rx, beep, freq, duty)` | Initialise C-direct UART and beep PWM |
| `press_row_ki(row, ki)` | Assert a key in the keyboard matrix |
| `release_row_ki(row, ki)` | Release a key from the matrix (also sets post-release KEY_INT pulses) |
| `get_last_key()` | Return the last received HID scancode (read-and-clear). In the PIO-USB build (`USE_PIO_USB=ON`), this also internally calls `usb_host_core_task()` (services the USB host) on every call. Every key-polling loop in `mp/` (boot-time menus and the Emulator Menu included) reads keys through this one function, so centralizing the service call here means no individual loop has to call it explicitly |
| `get_held_cursor_key()` | Return the physically-held cursor key scancode (0 = none) |
| `steer_next_key_int(row)` | Steer the next KEY_INT to a specific row and fire it immediately |
| `process_usb_key(scancode, pressed)` | Manual test hook to inject a single key event into the C core. Actual USB HID report parsing happens entirely inside `usb_host_core.c` and never goes through this module |
| `inject_usb_key(code, pressed)` | Press / release a USB HID key code through the same keymap as a USB keyboard |
| `inject_kbd_report(buf)` | Enter an 8-byte boot keyboard report, turned into presses / releases by diffing with the previous one (used by Bluetooth keyboards; state separate from the USB keyboard's; `bytes(8)` releases every key) |
| `build_time()` | Return the firmware build date/time string |
| `set_debug(bool)` | Enable/disable CPU instruction trace |
| `set_key_debug(bool)` | Enable/disable key input trace |
| `set_lcd_debug(bool)` | Enable/disable LCD write trace |

### `lcd_c` module (`src/modlcd_controller.c`)

Emulates the HD61830 LCD controller and drives the SPI display.

| Function | Description |
| --- | --- |
| `init()` / `clear()` | Initialise internal state / clear VRAM and colour VRAM |
| `ctrl(data)` / `write(data)` / `read()` | Raw access to the LCD controller protocol (control / data write / read) |
| `setup_display(spi_id, cs, dc, scale, x, y, baudrate=0)` | Attach a physical SPI display |
| `render()` | Render to SPI if the dirty flag is set |
| `wait_for_idle()` | Wait for an in-flight SPI transfer to finish |
| `is_dirty()` / `mark_dirty()` / `clear_dirty()` | Manage the dirty flag |
| `get_vram()` | Return the current monochrome VRAM as bytes |
| `get_color_vram()` | Return the per-pixel colour VRAM (VDP) bytes |
| `get_pixel(x, y)` | Return whether a given pixel is lit |
| `blit_reversed(src, dst_off)` | Mirror-blit the VRAM |
| `is_display_on()` | Return the HD61830 display on/off state |
| `load_charset(data)` | Load the `charset.bin` used for character detection |
| `set_colors(fg, bg)` / `set_bg_colors(on_bg, off_bg)` | Set lit/unlit pixel colours in RGB565 |
| `set_vdp_enable(bool)` / `get_vdp_enable()` | Enable/disable per-pixel colour VRAM (VDP) |
| `set_vdp_init_done(bool)` / `vdp_init_done()` | Force-set / read the VDP "initial fill done" flag (see §8) |
| `vdp_sync_enable()` | Sync VRAM → colour VRAM (pages 0-3) using the current colour settings, then enable VDP |
| `vdp_any_write()` / `vdp_write_count()` | Query whether/how many times VDP has been written |
| `vdp_write(reg, data)` | Directly write a VDP register |
| `get_num_pages()` / `set_num_pages(n)` | Get/set the number of display pages (64-dot row support) |
| `set_debug(bool)` | Enable/disable LCD write trace |
| `set_scale(num, den=1)` | Set the display scale factor (integer or fractional) |
| `WIDTH` / `HEIGHT` | Screen size constants (192 / 32) |

Use the `LCDControllerC` wrapper class in `lcd_controller_c.py` in normal code.

### `usb_host` module (`src/modusb_host.c`)

Exposes RP2350 USB host (TinyUSB HID) to MicroPython. The same API works for both the native
host (`USE_PIO_USB=OFF`, not the default) and PIO-USB (`USE_PIO_USB=ON`, default, GP4/GP5) paths
-- `src/usb_host_core.c` branches internally.

- `init()` / `probe()` / `task()`: initialise the USB host stack, probe devices, and service the host task.
  `task()` only does anything on a PIO-USB build (calls `tuh_task()`); it's a no-op on a native
  build, where an ISR-driven background timer services the host instead.
- `start_bg_timer()` / `stop_bg_timer()`: start/stop the background task timer. Only meaningful
  on a native build. A no-op on a PIO-USB build (`tuh_task()` is called from the main loop and
  from `hd61700.get_last_key()` instead -- see below).
- **Centralized servicing on PIO-USB builds**: since an ISR-driven background timer isn't
  available there, something has to call `tuh_task()` (`usb_host_core_task()`) periodically
  from non-ISR code. This happens both in the main loop (`mp/main.py`) and, centrally, inside
  `hd61700.get_last_key()` (`src/modhd61700.c`) -- which every key-polling loop calls, including
  the boot-time menu (`boot_session.py`) and the Emulator Menu (`emulator_menu.py`).
  **Any new key-polling loop must read keys through `hd61700.get_last_key()`** -- a loop that
  reads HID state some other way won't service the USB host on a PIO-USB build, and keys will
  silently stop working.
- `debug()` / `debug2()` / `debug3()` / `debug4()`: real-hardware PIO-USB bring-up diagnostics
  (enumeration event history, EP0 errors, etc.). All return zero on a native build.
- Actual HID report parsing (press/release detection) happens entirely in C: `tuh_hid_report_received_cb()` in `src/usb_host_core.c` calls `c_kb_process_usb_key_extern()` directly and never goes through Python.
- Used together with `hd61700.keyboard_config_adv()` / `keyboard_config_base()` for keymap configuration.
- `hd61700.process_usb_key(scancode, pressed)` is a manual test-injection hook and belongs to the `hd61700` module, not `usb_host`.

### `dotds64` module (`src/moddotds64.c`)

A small standalone module providing the native call_hook implementation for
`mp/ext/dotds_64dot.py` (the 64-dot display mode internal fix; see §9 and
`extension_api.md`). The DOTDS (`&H022C`) and single-char quick display
(`&H02BD`) overrides are hot paths (fired on every screen redraw and on
every character printed via PRINT, respectively), so they are implemented
in C to avoid MicroPython call overhead.

| Function | Description |
| --- | --- |
| `dotds_hook()` | DOTDS override. Identical logic to `_dotds_override()` in `mp/ext/dotds_64dot.py` |
| `char_hook()` | Single-char quick display override. Identical logic to `_char_display_override()` |

**Design rationale**: this functionality is deliberately kept out of the `hd61700` CPU core itself
(subroutine hook implementations are factored into their own module rather than folded into the
core). `hd61700` only exposes small, generic C functions for other modules to read CPU state —
none of the 64-dot-specific logic lives in the core. LCD state access reuses the existing
`lcd_c_get_state()` accessor (`modlcd_controller.c`).

| Function (all plain file-to-file `extern`, not exposed to Python) | Description |
| --- | --- |
| `uint8_t hd61700_get_reg(int idx)` | Read general register `$idx` (equivalent to `hd61700.get_reg()`) |
| `uint8_t hd61700_mem_read(uint16_t addr)` | One-byte read via the CPU bus path (equivalent to `hd61700.read_mem()`). Includes side effects such as MMIO trapping and the UART-RX interrupt/sleep-wake check, so only use this where a real "CPU reads memory" access is actually intended |
| `uint8_t hd61700_ram_read(uint16_t ram_offset)` | Side-effect-free direct read from main RAM (`0x6000`–`0x7FFF`, addressed by RAM-relative offset). Use this for bulk copies (e.g. DOTDS's LEDTP transfer) — calling `hd61700_mem_read()` in a loop there would re-trigger its UART side effect hundreds of times |

`mp/ext/dotds_64dot.py`'s `register()` tries `import dotds64` and, if it succeeds, registers
`dotds64.dotds_hook`/`char_hook` as call hooks. On older firmware where the module doesn't exist,
it catches the `ImportError` and falls back automatically to the Python implementations
(`_dotds_override()`/`_char_display_override()`).

### `bt_sm` module (`src/modbt_sm.c`)

BLE pairing helper for `mp/bt_keyboard.py` (Pico 2 W only; an empty stub on other boards).
MicroPython's BTstack binding does not answer the Security Manager's user-response events and keeps
pairing data in RAM only; this module fills those gaps.

| Function | Description |
| --- | --- |
| `init()` | Register the event handlers. Call after `BLE().active(True)`. `False` on firmware without pairing support |
| `passkey()` | Passkey for the user to type on the keyboard (-1 if none). Just Works and numeric comparison are confirmed automatically |
| `status()` | `(confirms, pairing status, reason, disconnect reason, encryption status)`. Encryption status 0x06 means the peer lost its keys |
| `bonds()` / `bond_add(bond)` / `bond_remove(addr_type, addr)` | Export / restore / remove entries of BTstack's LE device DB (saving to `/bt_keyboards.json` is done in Python) |
| `log()` / `log_clear()` | Recent HCI/SM events with timestamps, for diagnosis |

### `bt_classic` module (`src/modbt_classic.c`)

Bluetooth Classic HID keyboard host (BTstack's `hid_host`; Pico 2 W only), running on the BTstack
instance started by MicroPython's `bluetooth` module. Input reports are decoded with the keyboard's HID
descriptor into the 8-byte boot layout and entered through the same path as
`hd61700.inject_kbd_report()`. Link keys are held in a 4-entry DB in this module; Python saves them.

| Function | Description |
| --- | --- |
| `available()` / `init()` | Whether Classic is built in / initialise (after `BLE().active(True)`) |
| `pair(on)` | Start / stop searching for and pairing a keyboard (devices whose Class of Device is keyboard only) |
| `set_connectable(on)` | Accept reconnections from paired keyboards (page scan) |
| `state()` / `peer()` / `disconnect()` | State (0 idle, 1 searching, 2 connecting, 3 connected) / peer `(addr, name)` / disconnect |
| `passkey()` / `pin()` | Passkey (SSP) / PIN (legacy pairing) to show |
| `keys()` / `key_add(addr, key, type)` / `key_remove(addr)` | Export / restore / remove link keys |
| `status()` / `last_report()` | Diagnostics |

---

## 4. CPU Core Details

### Memory Mapping

The `hd61700` module supports two memory modes:

1. **C-Managed (Default)**: Static C buffers (`rom0_buf`, `ram_buf`, `bank*_buf`) are accessed directly by the CPU core. Best performance.
2. **Python-Managed (Debug)**: Every memory access triggers a Python callback. Useful for debugging but much slower.

See `doc/memory_map.md` for the full address layout.

### Peripheral I/O

- **Port I/O**: HD61700 P0–P7 ports are mapped to Python callbacks via `set_port_callbacks()`. C-direct mode uses `set_port_direct()` for UART TX and beep PWM.
- **LCD (HD61830)**: Emulated by the `lcd_c` C module.
- **SIO MMIO (0x0C00–0x0C03)**: Bridge between the PB-1000's SIO registers and the PIO UART.

---

## 5. SD Card Profile System

### Profile Directory

Each subdirectory of `/sd/rams/` is one profile. `boot_session.scan_profiles()` enumerates them at startup.

```text
/sd/rams/
  default/
    pb1000.ini    # Profile-specific settings (optional)
    rom0.bin      # Profile-specific ROM (optional; global ROM used otherwise)
    ram0.bin      # Saved standard RAM
    ram1.bin      # Saved expanded RAM1 (optional)
    regs.json     # Saved CPU registers
```

The same `/sd/rams/` directory is also used by the emulator menu RAM Save/Load feature.

### Configuration Merge

Files are loaded in order: flash `/pb1000.ini` → `/sd/pb1000.ini` → `<profile>/pb1000.ini`. Later entries override earlier ones. `config.py`'s `load_config(profile_dir)` returns the merged dict.

### File Search Priority

`_get_storage_path()` searches in this order:

1. `profile_dir/` (if specified)
2. `/sd/`
3. `/roms/`
4. `/` (root)

### Rule: adding a new config item (2026-10-18-)

Whenever a new key is added to `config.py`'s `_DEFAULTS`, also add a matching
entry to `mp/setup_menu.py`'s `SCHEMA` list, so it's editable from the F1 boot
menu's setup screen. Each `SCHEMA` row is a 6-tuple
`(section, key, kind, extra, curated, flash_only)` (`kind`: `"bool"`/`"enum"`/
`"int"`/`"str"`; `extra`: the enum's choice list, or an int's `(min, max)`,
else `None`; `curated`: shown by default when `False` it only appears with
`ALL=ON`; `flash_only`: hide this item when editing anything other than the
flash-root `/pb1000.ini`).

---

## 6. Subroutine Hook (Call Hook) Feature

Intercepts any address reachable from BASIC's `CALL` statement (internally push+JP) and calls a Python or C-native function instead.

### How It Works

A PC check is inserted at the top of the `hd61700_execute()` loop (before instruction fetch). When the PC matches a registered address:

1. The Python or C-native function is called (no arguments).
2. The return address is popped from the stack (×2) and incremented by 1 (word-address carry); the PC is set to that value (simulating RTN).
3. 15 cycles are consumed and execution continues.

> **Note**: the steps above describe the generic path — "PC equals a hooked address right
> before instruction fetch." Separately, the `CAL IM16` (0x70-0x77), `JP IM16` (0x30-0x37),
> and `JR` (0xB0-0xB7) opcodes each also check `call_hook` directly against their target
> address *before* the jump happens, and their interception behavior differs (CAL: skips the
> push entirely; JP/JR: skips the jump only, never touching the stack). If the same registered
> address is instead reached via some other path — e.g. `JP $` (register-indirect) — it falls
> through to the generic path above (pop 2 bytes off SS) instead. **So the same hooked address
> can have different stack side effects depending on which instruction reached it.** This
> mechanism also never looks at the Python function's return value — once registered, an
> address is always intercepted (there's no way to "pass through" selectively). To target one
> specific call site only (e.g. when a target address has exactly one known, fixed caller),
> hook the *caller's* address instead and have the hook function manually push onto the stack
> to redirect into the real routine.

### Python API

```python
# Register a hook (enabled by default)
# owner is an arbitrary label string. If omitted, fn.__name__ is used instead
# (often unhelpful for lambdas, so extension modules should pass it explicitly).
system.register_call_hook(0x5E20, my_handler, owner="myext")

# Remove a hook
system.unregister_call_hook(0x5E20)

# Temporarily disable / re-enable without removing
system.disable_call_hook(0x5E20)
system.enable_call_hook(0x5E20)

# List all registered hooks as (address, owner, enabled) tuples — this is
# what the emulator menu's "Hook Status" screen uses to render its list.
system.list_call_hooks()
```

### C-Native Hooks

Hooks defined as `MP_DEFINE_CONST_FUN_OBJ_0` run at native C speed:

```c
STATIC mp_obj_t hook_my_func(void) {
    /* read/write registers via hd61700 API */
    return mp_const_none;
}
MP_DEFINE_CONST_FUN_OBJ_0(hook_my_func_obj, hook_my_func);
```

See `doc/extension_api.md` for further details.

### 6.1 Memory Write Hook

Separately from call hooks, this mechanism intercepts **memory writes** to any address range.
`c_mem_direct_write()` calls `c_mem_write_hook_dispatcher()` before performing the write; for each
registered range it invokes a Python function as `fn(addr, data, bank)`. If the function returns `True`,
the write itself is cancelled.

```python
# Register a hook over an address range (addr_start..addr_end; a single byte if omitted)
# owner works the same way as for call hooks (an arbitrary label; defaults to fn.__name__).
system.register_mem_write_hook(0x68D0, my_write_handler, addr_end=0x68D0, owner="myext")

# Remove a hook
system.unregister_mem_write_hook(0x68D0)

# Temporarily disable / re-enable without removing
system.disable_mem_write_hook(0x68D0)
system.enable_mem_write_hook(0x68D0)

# List all registered hooks as (addr_start, addr_end, owner, enabled) tuples
system.list_mem_write_hooks()
```

### 6.2 Hook Status (Emulator Menu)

A menu entry that lists every currently registered call_hook and mem_write_hook — address,
owning module (owner), and enabled/disabled state — using `system.list_call_hooks()` /
`system.list_mem_write_hooks()`. Available from the Win+F7 emulator menu as **Hook Status**
(`_do_hook_status()` in `emulator_menu_debug.py` — compiled on demand, along with CPU Status,
the first time either is opened in a running session). Use Up/Down to scroll, ESC to close. Handy when
debugging which extension owns a given address, or confirming a hook was correctly
disabled/enabled (e.g. in MENU display mode).

`mp/ext/dotds_64dot.py` is a real-world example: it registers a memory write hook on the DSPMD register
(0x68D0) and toggles call hooks on or off depending on the value written (64-dot display row support).
This whole mechanism is unconditionally disabled when `[display] lcd_height = 32` (the default) —
the ROM's native implementation runs untouched — since the fix is unnecessary (and actually harmful)
in 32-dot mode.

### 6.3 Native Dirty-Range Watch

`register_mem_write_hook()` (6.1) calls a Python `fn(addr, data, bank)` on every matching
write, which is fine for watching a single register or a few bytes, but **causes a serious
slowdown when the watched range spans a multi-KB region**, for two reasons.

1. Registering even one `set_mem_write_hook()` makes `mem_writebyte()`/`_iz()`/`_stack()`
   (`src/hd61700.c`) stop taking the `ram_ptr`/`bank_ptr` direct-pointer fast path for
   **the union of all registered hooks' ranges** (`[min_addr, max_addr]`), falling through
   to the `mem_write()` callback (`c_mem_direct_write()`, several extra range checks)
   instead. Even addresses that don't match any individual hook's own range still pay this
   cost if they fall inside the combined range.
2. Within that combined range, a write that does match a hook's own range additionally
   triggers `mp_call_function_n_kw()` (a full MicroPython interpreter call) on every single
   byte. That cost dwarfs native instruction execution, and when the watched region is
   written often (e.g. the PB-1000 file area sits right next to the running BASIC program's
   own workspace and can span several KB, or all of RAM1), the whole emulation becomes
   visibly slower. (`mp/ram_autosave.py`'s first implementation hit exactly this, and
   switched to the mechanism below.)

For the case where "I don't need to see each individual write, just whether anything in
this range changed since I last checked, and the min/max of what changed," a lighter,
C-only alternative avoids both costs:

```c
// hd61700.set_native_dirty_watch(slot, addr_start, addr_end, bank_filter=-1)
// slot: watch slot number, 0..NATIVE_DIRTY_WATCH_MAX-1 (4).
// bank_filter: -1 (default) matches any bank; 0-3 restricts to that bank
//              (for the 0x8000-0xFFFF banked region).
// Re-registering the same slot overwrites its config and resets any
// pending dirty range.
hd61700.set_native_dirty_watch(0, 0x6941, 0x7FFF)
hd61700.set_native_dirty_watch(1, 0x8000, 0xFFFF, 1)  // bank==1 only

// hd61700.clear_native_dirty_watch(slot)
hd61700.clear_native_dirty_watch(1)

// hd61700.poll_native_dirty_watch(slot) -> (min, max) | None
// Reads and clears the pending dirty range (consumed once per poll).
// Meant to be called at low frequency, e.g. once per main-loop iteration.
rng = hd61700.poll_native_dirty_watch(0)
if rng is not None:
    lo, hi = rng
```

How this differs from `register_mem_write_hook()`:

- Detection happens with **plain integer comparisons in C** (`native_dirty_track()` in
  `src/hd61700.c`). No Python function is ever called.
- It **never disables the `ram_ptr`/`bank_ptr` fast path.** It's entirely independent of
  6.1's `mem_write_hook_active` and runs alongside it.
- Writes can't be cancelled (there's no equivalent of `set_mem_write_hook()`'s callback
  returning `True`) — this is observation-only.
- Configuration survives a CPU reset (`hd61700.reset()`): it's restored from
  `modhd61700.c`'s shadow table (`native_dirty_watch_cfg[]`), the same pattern used for
  call_hook/mem_write_hook in 6.1. Any pending dirty range itself, however, is lost on
  reset.

Use this for "watch a wide range, but don't care about individual write contents" cases
(`mp/ram_autosave.py` is the motivating example — see section 15). Keep using
`register_mem_write_hook()` (6.1) for narrow, register-style watches that need to inspect
each write's address/data/bank as it happens.

---

## 7. LCD Character Detection (formerly Serial Console; Python-side wiring removed)

> [!NOTE]
> The detection pipeline this section describes still exists in the C core
> (`src/modhd61700.c`), but its only Python-side caller —
> `PB1000System.console_uart`'s property setter, which called
> `cpu_core.set_lcd_char_callback(...)` — was removed on 2026-08-22, so
> `py_lcd_char_cb` now stays `MP_OBJ_NULL` forever and the whole pipeline is
> permanently inert. It was already guarded by `py_lcd_char_cb !=
> MP_OBJ_NULL`, so this is safe with no C-core changes (no rebuild needed).
> What follows is kept as a reference for how it worked while active.

LCD VRAM writes are intercepted by `c_lcd_direct_write()`. When 6 columns of pixels are accumulated they are matched against `charset.bin` (0x20–0x7E) to identify the character code.

```text
CPU writes to LCD VRAM
  → c_lcd_direct_write() accumulates 6 pixel columns
  → cdet_match_charset() matches against charset.bin
  → py_lcd_char_cb (Python callback) is called
  → PB1000System._on_lcd_char_output(code)
  → console_uart.write(bytes([code]))   ← output over UART
```

Space characters (0x20) have an all-zero glyph identical to a blank LCD area. A per-row `_cdet_row_has_text` flag prevents blank areas from being misidentified as spaces.

---

## 8. Colour Display (VDP)

Enabling the per-pixel colour VRAM in `lcd_c` switches the display from monochrome to arbitrary per-pixel colour.

```python
system.lcd.set_vdp_enable(True)   # enable colour VRAM
system.lcd.set_vdp_enable(False)  # revert to global colour settings
```

MMIO addresses 0x0C20–0x0C24 allow BASIC programs or machine code to write colour VRAM directly (see `doc/memory_map.md`).

`[display] vdp_enable` (`pb1000.ini`, changeable from the F1 setup menu) sets this at boot (it
simply calls `set_vdp_enable()` internally; before 2026-08-22 this was a runtime toggle in the
emulator menu instead).

For colour VRAM to actually be used while rendering, `set_vdp_enable(True)` alone is not enough — the
`vdp_init_fill_done` flag (readable via `vdp_init_done()`) must also be set. This flag is normally set
automatically by a CPU-side VDP port write (`lcd_c.vdp_write()` reg=2, with data != 0xFF). Extensions that
write to colour VRAM directly via `get_color_vram()` (e.g. `mp/ext/vram_loader.py`) bypass that path, so they
must call `set_vdp_init_done(True)` explicitly — otherwise the renderer keeps falling back to the monochrome
VRAM.

### Global LCD Colours

The lit and unlit pixel colours can also be configured globally without using per-pixel VDP mode.
`set_colors(fg_rgb565, bg_rgb565)` on the `lcd_c` module accepts RGB565 values.
The `[display]` section in `pb1000.ini` stores these as RGB332:

| INI key | Format | Default | Description |
| --- | --- | --- | --- |
| `fg_color` | RGB332 (0–255) | `0` (black) | Colour of lit pixels |
| `bg_color` | RGB332 (0–255) | `180` (0xB4, bluish grey) | Colour of unlit pixels |

`main_boot.py` converts RGB332 → RGB565 at startup and applies the values via `system.lcd.set_colors()`.

---

## 9. Cursor Key Auto-Repeat (`CursorRepeatManager`)

`mp/main_input_cursor.py`'s `CursorRepeatManager` class implements automatic cursor key repeat
for PB-1000 emulation.

### How It Works

The PB-1000 ROM KEY_INT ISR uses edge detection: it processes a cursor key only when the key transitions from absent to present in the matrix scan. Holding a key does not produce repeat events.

The `CursorRepeatManager` synthesises a release/re-press cycle against the ISR:

```text
ARMED (key held for 400 ms)
  → FIRE: release_key() + steer_next_key_int(row)
  → RELEASE phase (175 ms): ROM scans the cursor row and sees KY = 0
  → press_key() + steer_next_key_int(row)
  → PRESS phase (100 ms): ROM scans and sees the cursor key
  → release_key() + steer_next_key_int(row)
  → cycle repeats
```

The ISR alternates between scanning row 0 and the cursor key row at 25 ms intervals. Clearing the ROM's hold state requires approximately 7 consecutive empty scans of the cursor row, hence `_RELEASE_MS = 175 ms`.

### Timing Parameters

| Parameter | Default | Description |
| --- | --- | --- |
| `_DELAY_MS` | 400 ms | Delay before first repeat fires |
| `_RELEASE_MS` | 175 ms | Duration key is absent from the matrix |
| `_INTERVAL_MS` | 100 ms | Duration key is present in the matrix |

### Required C APIs

| API | Description |
| --- | --- |
| `hd61700.get_held_cursor_key()` | Returns the scancode of the physically-held cursor key |
| `hd61700.steer_next_key_int(row)` | Sets `c_kb_ia_select` to the given row and fires KEY_INT immediately |
| `hd61700.release_row_ki(row, ki)` | Clears the matrix bit and sets `c_kb_post_release_pulses_remaining` |

---

## 10. Extension API (`ext/` Modules)

Allows BASIC programs to call Pico 2 peripherals (I2C, SPI, WiFi, etc.) via the `CALL` instruction.

- Place a module in `mp/ext/` (on the device: `/ext/` or `/sd/ext/`).
- If the module defines `register(system)`, it is called automatically on startup.
- Parameters and results are exchanged via the extension work area (0x5F00–0x5FFF).
- Every module under `ext/` (`bank_loader.py`, `vram_loader.py`, etc.) is **optional** — it only
  does anything once a BASIC program explicitly `CALL`s it, and has no effect on the emulator's
  core operation otherwise (the exception is `dotds_64dot.py`, an internal fix for 64-dot display
  mode — it automatically enables/disables itself based on `[display] lcd_height`, and is always
  inactive in 32-dot mode).

See `doc/extension_api.md` for the full specification.

---

## 11. PIO UART (RS-232C)

A software UART implemented with RP2350 PIO state machines emulates the PB-1000's RS-232C port.

- Default pins: GP6 (TX) / GP13 (RX)
- Pins are changeable via `[rs232c] tx_pin`/`rx_pin` in `pb1000.ini` (read by
  `initialize_usb_host_and_pio()` in `main_boot.py`, passed to `PioUart(tx_pin=..., rx_pin=...)`)
- Baud rate: configured via `[rs232c] baudrate` in `pb1000.ini` (default 9600 bps)
- `pio_uart.py` contains the `PioUart` class
- `service_pio_uart_bridge()` in `main_runtime.py` bridges the SIO MMIO (0x0C00–0x0C03) and `PioUart` in the main loop

---

## 12. Debugging and Tracing

### C-Side Debugging

Enable verbose tracing from Python:

```python
import hd61700
hd61700.set_debug(True)     # CPU instruction trace
hd61700.set_key_debug(True) # Key input trace
hd61700.set_lcd_debug(True) # LCD write trace
```

**Warning**: full CPU tracing generates very high UART output volume. Use only for short test sequences; otherwise the UART buffer will stall the emulator.

### Wake Trace

`mp/main_diag.py` provides wake-path diagnostic helpers. It is independent of the normal execution flow.

---

## 13. Build System

`src/micropython.cmake` is included as a `USER_C_MODULES` target in the MicroPython build.
See `doc/build_guide.md` for the complete build procedure.

---

## 14. UTF-8 Conventions

All text files in this project use UTF-8 encoding.

- Markdown, Python source files, and configuration files: UTF-8
- Python source: UTF-8 without BOM (recommended)
- When saving from Windows PowerShell, verify no encoding issues occur

### Recommended File Handling in Python

```python
from pathlib import Path

text = Path("doc/example.md").read_text(encoding="utf-8")
Path("doc/example.md").write_text(text, encoding="utf-8")
```

- PowerShell `Set-Content` may be affected by BOM handling or the active code page
- To strip a BOM from an existing file: read with `utf-8-sig`, write back with `utf-8`

## 15. RAM Autosave (`mp/ram_autosave.py`)

### Purpose

Without an explicit "RAM Save" (Emulator Menu), losing power normally loses everything
since the last explicit save. The real PB-1000 keeps its RAM contents through battery
backup even without an explicit save. To close this gap, file create/update/delete
activity inside the emulated PB-1000 mirrors `ram0.bin` (+ `ram1.bin` when expansion RAM
is in use) into a flash-resident cache (`/.autosave/<profile name>/`, always on internal
flash's root vfs -- independent of the profile's own save location, `<profile_dir>`,
normally `/sd/rams/<name>`. See "Where the cache lives" below.)

This cache is entirely separate from the user's own explicit save files and never
overwrites them.

### Where the cache lives

An earlier implementation used `<profile_dir>` directly (i.e. put the cache next to the
profile's own save data). `profile_dir` is normally `/sd/rams/<name>`
(`boot_session.PROFILE_ROOT`), i.e. on the SD card -- which caused two problems:

1. This module's debounce timing (below) is based on internal-flash latency
   (`mp/test/bench_ram_autosave_write.py`, ~130ms ram0-only / ~480ms with ram1), which
   doesn't apply to SD card I/O.
2. LCD output showed flicker similar to ordinary SD card access during a flush (the SD
   card shares the SPI bus with the LCD, so SD traffic collides with the LCD's own SPI
   updates). More fundamentally, the whole point -- surviving an unexpected power loss --
   shouldn't depend on a removable SD card's presence or state.

`RamAutosave._compute_cache_dir()` therefore never references the profile's own storage
location at all, and always writes under internal flash's root vfs,
`/.autosave/<profile name>/` (the profile name is `profile_dir`'s last path segment, to
keep multiple profiles' caches from colliding; a fixed `_default` when no profile is
selected).

### Detection

The PB-1000's file system manages the file area's boundaries through fixed-address work
variables (`HIMEM`/`BASEN`/`MEMEN`/`DATDI`/`BASDI`/`DIREN`, `&H6941`-`&H694C`; see
`references/sysvars.txt`). Two mechanisms of different weight detect activity there:

1. **Boundary-pointer hook** (fixed, `&H6941`-`&H694C`, `register_mem_write_hook()`,
   section 6.1): detects file create/delete/resize (the file area's boundaries move). On a
   hit, watch 2's range is recomputed and the change gets flushed to the cache (see
   "Differential flush" below for how). This range is only 12 bytes and rarely written, so
   the Python-callback mechanism's cost here is negligible.
2. **Native dirty-range watch on the file body** (dynamic, `HIMEM`..`DIREN`,
   `hd61700.set_native_dirty_watch()`, section 6.3): catches same-size in-place overwrites
   (e.g. a game's fixed-format save data, which watch 1 alone can't detect). The touched
   address range's min/max is tracked entirely in C (no Python call), read back via
   `poll_native_dirty_watch()` on the next main-loop iteration, and only that range is
   patched into the cache file (seek+write) -- never a full rewrite.

   This was originally also implemented with `register_mem_write_hook()` (6.1), but the
   PB-1000 file area sits right next to the running BASIC program's own workspace and can
   span several KB or all of RAM1 -- the per-write Python call cost, compounded by the
   side effect of disabling the CPU core's direct-pointer fast path across the whole
   combined watch range, made overall emulation visibly slower. Switching to the native
   mechanism in 6.3 fixed this.

When `DIREN` (the file area's end) exceeds `0x7FFF`, the file area has grown into
expansion RAM (bank1, `0x8000`-`0xFFFF`); watch 2's range then extends there too (filtered
to `bank==1` writes only -- `ram2`/`ram3` stay out of scope). Watch 2's low bound on
bank1 is `max(HIMEM, 0x8000)`, not unconditionally `0x8000`: `HIMEM` itself can land at or
above `0x8000` (expansion RAM) for a valid profile, and the `0x8000`..`HIMEM` region in
that case isn't file content at all -- it's BASIC's own numeric/string variable tables
(`FORSK`/`GOSSK`/`TONDT`/`DTTB`/`TOSDT`/`PTSDT`, `references/sysvars.txt`). Without
raising the low bound to `HIMEM`, that region gets misclassified as file content, and
ordinary variable updates during normal BASIC execution -- with no file access at all --
keep that slot dirty continuously, triggering unnecessary flushes.

Watch 1's callback runs from inside CPU instruction execution, so it only does cheap
bookkeeping, never file I/O. Watch 2 never goes through a Python callback at all. The
actual cache write happens in `RamAutosave.poll()` (called once per main-loop iteration).

### Debouncing the flush

`BASEN` (the end of the BASIC-files region) moves not just on file create/delete, but also
**every time a single BASIC program line is entered or edited** (its tokenized byte length
changes). So the boundary-pointer hook fires on essentially every ENTER keypress while
writing a program. Flushing immediately and synchronously on every hit (`_flush_full()` --
a real write to internal flash, measured at ~130ms for ram0 alone and ~480ms with ram1, see
`mp/test/bench_ram_autosave_write.py`) would stall on every line committed while editing --
this was in fact the actual cause of a visible slowdown that remained even after the fix in
section 6.3/15 above.

To avoid this, the hook-to-flush path is debounced (`RamAutosave.poll()`,
`_FULL_FLUSH_DEBOUNCE_MS` / `_FULL_FLUSH_MAX_WAIT_MS`). A hit immediately re-ranges watch
2 (no file I/O, cheap), but defers the actual `_flush_full()` until
`_FULL_FLUSH_DEBOUNCE_MS` (800ms by default) has passed with no further hits. A burst of
several lines typed in a row keeps pushing the deadline out and collapses into a single
flush once things go quiet. To keep an unexpected power loss from losing too much during a
long uninterrupted editing session, `_FULL_FLUSH_MAX_WAIT_MS` (5000ms by default) caps how
long the flush can be deferred since the first pending hit.

### Differential flush

Even with debouncing, rewriting the whole of `ram0` (up to 8KB) / `ram1` (up to 32KB) every
time a hit finally triggers a flush wouldn't change the cost of that one flush (measured at
~130ms for ram0 alone, ~480ms with ram1). The boundary-pointer-triggered flush
(`_flush_boundary_triggered()`) turns out not to need a full rewrite either, for the
following reason, and is implemented accordingly.

Any byte that a file-area operation can possibly change falls into one of three categories:

1. The boundary pointers themselves (`&H6941`-`&H694C`, 12 bytes, in the fixed area below
   `HIMEM`)
2. Content at or above `HIMEM` (including directory-entry shifts)
3. Workspace below `HIMEM` (e.g. the `IOBUF` used by SAVE/LOAD) -- scratch space that
   doesn't affect file-state correctness

Category 2 is already being captured continuously by watch 2 (the native dirty-range
watch), independently of whatever triggered it, so there's no need to re-scan it when the
boundary-pointer hook fires. Category 1 lives outside watch 2's range (below `HIMEM`), so it
is always included as a fixed 12-byte write. Category 3 can be ignored. In other words, the
union of "the fixed 12 boundary-pointer bytes" and "whatever watch 2 captured" is enough to
correctly reflect any file create/delete/resize, with nothing missed.

There are two exceptions where this doesn't hold, and a one-time full rewrite is used as a
fallback instead (`_need_full_ram0`/`_need_full_ram1`):

- `HIMEM` itself moves (e.g. a `CLEAR` statement): a byte written right before watch 2's
  slot 0 range switches over could be missed.
- `DIREN` crosses `0x7FFF` for the first time, newly arming the bank1 watch (watch 2's slot
  1): similarly, a byte written into bank1 right before that watch is armed could be missed.

Both are rare transition events, so paying the full-rewrite cost just that one time has
negligible overall impact.

### Known limitations

- If the active profile's own explicit save has no `ram1.bin` yet (so RAM1's buffer was
  never allocated at `PB1000System.__init__()` time), and the autosave cache has a
  `ram1.bin` anyway, that portion is skipped on boot-time restore (with a warning logged)
  rather than guessed at. Doing one explicit RAM Save first avoids this.
- `ram2.bin` / `ram3.bin` / `color_vram.bin` are out of scope entirely.

### Runtime on/off toggle (Win+F8)

Even with debouncing and differential flushing in place, some software still makes the
flush frequency itself noticeable (e.g. a game that keeps rewriting file content at short
intervals), so `main.py` has a runtime toggle on **Win+F8**. It just flips
`RamAutosave.enabled` (default `True`), independent of the `[emulator] ram_autosave`
config switch (which only controls whether this object gets constructed at all).
`poll()` checks `enabled` first and returns immediately when it's false, so watch 1 (the
boundary-pointer hook) and watch 2 (the native dirty-range watches) keep running either
way -- both already cost nothing measurable on their own (no per-write Python call, and
watch 1 is a fixed 12 bytes), so there's no need to tear them down and re-arm them on
every toggle. The only thing actually skipped is the flush I/O itself -- the real cost,
~130-480ms per occurrence. Anything changed while off isn't protected (turning this off
is an explicit trade of the power-loss safety net for less flash I/O, same as unchecking
the config option, just without a reboot). Turning it back on lets whatever dirty range
accumulated while off get flushed once, in one batch, the next time the debounce window
elapses (a one-time catch-up).

Toggling shows "Autosave: ON"/"Autosave: OFF" via `system.set_status()` (the dedicated bar
below the game screen, `pb1000.py`'s `_render_status_bar()`) for about 2 seconds. This bar
is the same shared region used for "SYSTEM RESET", PrtScn capture results, etc., and is
separate from the profile-name label `boot_status.py` draws in the top-left corner, so the
two never collide.

### Per-flush log output (`[emulator] ram_autosave_log`)

Setting `[emulator] ram_autosave_log` in `pb1000.ini` to `true` (default `false`) prints one
`[ram_autosave] flush #N slot=S NbytesB full=F Nms` line per flush. Off by default because
an actively-written profile can flush several times a second (beyond the print cost itself,
an f-string would allocate a small amount of heap on every format, which is why this uses
plain `print(..., sep="")` instead). The same setting also gates the variable-area snapshot
log below.

### Cache-write stats display (Win+PageUp)

**Win+PageUp** shows the cumulative flush count, bytes written, and average time per
flush since boot, in the same status bar (`RamAutosave.stats_summary_line()`), via the
same `system.set_status()` mechanism as Win+F8. The counters
(`stat_flush_count`/`stat_bytes_written`/`stat_total_flush_ms`, etc., updated by
`_stat_record()` after each successful flush, with no log output) are kept only for this
boot session (reset on reboot, never persisted) -- useful as a rough gauge of how much
flush activity a given piece of software causes.

### Boot-time restore (`restore_from_cache()`)

The cache file as a whole isn't always fully current (see "Differential flush" above --
`_flush_full()`, a full rewrite, only runs once at cache creation and again right after
`HIMEM`/`DIREN`'s own watch range changes; every other flush is a `_flush_partial()`
patching only the tracked range). So `restore_from_cache()` doesn't simply overlay the
whole loaded ram0/ram1 with the cache file -- it overlays only **the 12-byte boundary-
pointer block plus the content range from HIMEM (as recorded in the cache's own pointer
bytes -- not the live system's current HIMEM) to DIREN**. Everything else (OS work
variables, etc.) is left exactly as `load_state()` loaded it.

This is also the fix for a bug found on 2026-10-14: an earlier version used
`f.readinto()` to overlay the *entire* buffer at once, which could clobber live, already-
correct RAM with stale bytes from outside the tracked range (frozen since the cache's last
full rewrite). Symptom: key input worked right after a restore, but the emulated OS then
behaved erratically, and no later reset fixed it (the damage was in RAM content, which a
reset never touches).

What happens at boot when a cache is found is controlled by `[emulator]
ram_autosave_restore` (`main_entry.py`, 2026-10-18-): the default `prompt` shows the
on-screen confirmation (`confirm_restore_autosave()`, `boot_session.py` -- Enter=yes,
ESC=no, auto-yes after 10s with no input, matching the real PB-1000's battery-backed RAM
behaviour of picking up where you left off); `yes`/`no` skip that prompt and act as if that
answer had been given every time.

### Variable-area snapshot (`VarAreaAutosave`, 2026-10-17-)

Watch 1/2 above only ever cover the **file area** (`HIMEM`..`DIREN`,
`references/sysvars.txt`) -- the BASIC/CALC **variable area** below it (`IOBF`..`HIMEM`:
the I/O buffer, the character-operation stack, the FOR/GOSUB stacks, and the numeric/
string variable tables) is deliberately out of scope (`restore_from_cache()` only restores
the boundary pointers plus the file area's own content range precisely so it never
overlays this range with stale bytes -- see "Boot-time restore" above).

The variable area is rewritten continuously during ordinary BASIC/CALC execution (every
assignment, every FOR/GOSUB push/pop), so applying the same "native watch + debounced
flush" approach watch 1/2 use would mean near-continuous flushing any time the user is
actively calculating or running a program. Instead, a completely independent third
mechanism (the `VarAreaAutosave` class) takes **one snapshot of the whole variable area**,
only at the moment CAL mode becomes ready for input again.

- **Trigger detection**: the rising edge of (`MODE` byte, `&H6F51`, reads as **all bits
  clear** -- CAL mode) AND (`is_key_input_enabled()`, `REG_IE` bit 6, becomes true) is used
  as a proxy for "CAL mode just became ready for input". Entering CAL mode, returning after
  a program ends, and returning to the prompt after a calculation all land in this same ROM
  state (`MODE==0` + KEY_INT enabled), so one edge check is meant to cover all three.
  `references/sysvars.txt` documents bit 4 of `MODE` as "CALC", but 2026-10-18 real-hardware
  tracing (a Python write-hook on `&H6F51`) showed this was wrong: MENU writes `0x40` (bit
  6, MENU -- matches the doc), selecting `[basic]` from MENU writes `0x01` (bit 0, BASIC --
  matches the doc), but **pressing CAL writes `0x00`** (all bits clear) -- CAL mode is the
  all-clear state, not bit 4. The trigger condition above has been corrected to `MODE==0`
  accordingly, and the "entering CAL mode" moment has been confirmed on real hardware --
  typing `A=123`, power-cycling, and restoring now correctly brings `A` back (see "Bug found
  and fixed 2026-10-18 (part 2)" below). Whether the other two moments (returning after a
  program ends, returning to the prompt after a calculation) fire on the same condition (and
  not also, harmlessly, once per keystroke while typing at the CAL prompt -- see the
  `VarAreaAutosave` class docstring) is **still unverified on real hardware as of
  2026-10-18**.
- **Storage**: `vararea.bin` (same cache directory as `ram0.bin`/`ram1.bin`). A 1-byte
  magic number (`_VARAREA_CACHE_MAGIC`, so an old-format cache is never misread -- see
  "Bug found and fixed 2026-10-18 (part 2)" below), a 4-byte header (the `IOBF`/`HIMEM`
  values at detection time, little-endian uint16 each), an 18-byte "pointers to main
  memory areas" block (`IOBF`/`SSTOP`/`SBOT`/`FORSK`/`GOSSK`/`TONDT`/`DTTB`/`TOSDT`/
  `PDSTD`, `&H692F`-`&H6940`), then that range's raw content. Restore uses the header's own
  recorded `IOBF`/`HIMEM`, not the live system's current values -- same "the cache records
  its own boundaries" design as watch 1/2's `restore_from_cache()`. A content range
  spanning the `0x8000` boundary (a profile whose `HIMEM` reaches into expanded RAM) is
  written/restored across both ram0 and bank1 (the pointer block itself is always a fixed
  address below `0x8000`, so always ram0).
- **Debounce**: a fixed 500ms (`_VARAREA_DEBOUNCE_MS`) -- not coalescing a *stream* of
  writes the way watch 1/2's debounce does, just guarding against a double flush if the
  edge detection fires twice in quick succession.
- **Dirty check**: 2026-10-18 real-hardware tracing found `is_key_input_enabled()`
  toggling on every single main-loop poll tick even while completely idle at the CAL
  prompt, so the rising edge above fires continuously forever just from sitting idle (the
  500ms debounce only coalesces edges *closer together* than 500ms -- it does nothing once
  the gap between edges is itself >= 500ms, which is exactly this idle cadence). Fixed by
  making `_flush()` a no-op whenever the content to write is byte-identical to what was
  actually written last time (comparing a cheap checksum, not a full byte-for-byte copy).
  The edge detection and the checksum pass still run, but the flash write itself is skipped
  while idle. `discard()` also clears this comparison record -- otherwise a flush
  immediately after a discard, with byte-identical content to what was just deleted, would
  be wrongly skipped as a no-op, leaving no cache file at all when one was in fact due.
- **Restore**: called from `RamAutosave.restore_from_cache()` as
  `self.vararea.restore_from_cache()`, succeeding or failing independently of the file-area
  restore (e.g. a session with no file I/O at all, only calculations, can have a watch-3
  cache with no watch-1/2 cache). `has_pending_cache()`/`discard()` likewise treat all
  three watches together (any one pending counts; discard clears all three).
  **Bug found and fixed 2026-10-18**: `restore_from_cache()` originally `return False`'d
  immediately whenever `ram0.bin`'s boundary-pointer bytes were unreadable (its ordinary
  state in a session with no file I/O at all), which skipped the watch-3 restore entirely
  even when `vararea.bin` existed and was valid. Found on real hardware: typing `A=123`,
  power-cycling, and restoring brought `A` back as 0, logging
  `[ram_autosave] restore failed: boundary-pointer bytes unreadable.` instead of any
  vararea status. Fixed so the watch-3 restore is always attempted regardless of whether
  watch 1/2 has anything to restore.
  **Bug found and fixed 2026-10-18 (part 2)**: even after the above fix, a real-hardware
  report still showed a variable coming back as 0 after a restore the log reported as
  successful (`vararea=True`, correct lo/hi, correct byte count). Root cause:
  `VarAreaAutosave` only ever snapshotted/restored the `IOBF`..`HIMEM` **content** bytes,
  never the 18-byte "pointers to main memory areas" block (`references/sysvars.txt`:
  `IOBF` itself, `SSTOP`/`SBOT`, `FORSK`/`GOSSK`, `TONDT`/`DTTB`, `TOSDT`/`PDSTD`,
  `&H692F`-`&H6940`) that records how far the numeric/string variable tables and the
  FOR/GOSUB stacks currently extend *within* that content. Those pointers live below the
  content range they describe, so restoring content without them left the ROM using
  whatever stale values `load_state()` had loaded from the profile's last explicit save
  (predating the variable's creation) -- the bytes were genuinely restored, but the ROM
  still thought the table ended before them and reported the variable as undefined
  (BASIC's default value for an undefined numeric variable: 0). Fixed by snapshotting and
  restoring this pointer block together with the content (cache file format changed
  accordingly; a magic-number check rejects and discards an old-format cache rather than
  misreading it).
- **Log**: with `[emulator] ram_autosave_log` enabled, prints `[ram_autosave] vararea
  flush lo=0x.... hi=0x.... NB` (a different format from watch 1/2's `flush #N
  slot=...`). To check on real hardware whether this fires at the intended moments,
  enable this and watch for the line while entering/leaving CAL mode, running a
  calculation, and ending a program -- and whether it fires too often or not at all.
