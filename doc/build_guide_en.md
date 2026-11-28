# Build Guide

This guide explains how to set up the build environment and compile the custom MicroPython firmware for the PB-1000 emulator.

## Prerequisites

### 1. Toolchain and Dependencies

#### Windows (PowerShell)
We recommend using **WSL2** for the fastest and most reliable build experience. However, native Windows builds are also possible.
```powershell
# Install CMake, Python, Git
winget install Kitware.CMake Python.Python.3.11 Git.Git
# Download and install ARM GCC Toolchain from:
# https://developer.arm.com/downloads/-/gnu-rm
```

#### Linux (Ubuntu/Debian) / WSL2
```bash
sudo apt update
sudo apt install -y cmake gcc-arm-none-eabi libnewlib-arm-none-eabi build-essential git python3
```

#### macOS
```bash
brew install cmake gcc-arm-embedded python3
```

## Build Steps

### 1. Clone MicroPython
It is recommended to use the latest stable version of MicroPython.
```bash
git clone https://github.com/micropython/micropython.git
cd micropython
git submodule update --init --recursive
```

### 2. Build mpy-cross
The MicroPython cross-compiler is required for the build.
```bash
make -C mpy-cross
```

### 3. Prepare Pico SDK
Ensure the Pico SDK and its submodules are initialized within the MicroPython tree.
```bash
cd ports/rp2
make submodules
```

### 4. Build with PB-1000 Module

> [!IMPORTANT]
> The real hardware is supported in **two variants**: **Raspberry Pi Pico 2 W (`RPI_PICO2_W`)**
> and **plain Raspberry Pi Pico 2 (`RPI_PICO2`)**. Pick the `BOARD=` value and output filename
> (`firmware_pb1000_pico2w.uf2` / `firmware_pb1000_pico2.uf2`) matching your hardware; CFLAGS and
> `USER_C_MODULES` are identical for both. The `RPI_PICO2` build excludes WiFi/Bluetooth code
> (the CYW43 driver, etc.), so it boots correctly on hardware without a CYW43439 chip instead of
> hanging at `cyw43_init()`.

If you're building multiple Pico projects on the same machine, we strongly recommend giving each
one its own MicroPython clone rather than sharing one. `ports/rp2/build-<BOARD>/` holds build
caches (including `USER_C_MODULES` in `CMakeCache.txt`), and sharing a checkout across projects
risks one project silently reusing a cache configured for another, pulling in the wrong C modules.

Rather than pointing `USER_C_MODULES` directly at this repository's `src/micropython.cmake`, this
project's standard workflow syncs the C sources to a separate build-copy directory first (e.g.
`~/projects/hd61700/src/`) and points `USER_C_MODULES` at the **absolute path** of the
`micropython.cmake` inside that copy (see `.claude/rules/firmware-source-location.md` in this
repository for why — the copy exists so the master source in this repo is never accidentally
overwritten by the build).

```bash
# 1. Sync src/ from this repo into the build copy
cp -r /path/to/PB-1000_emu_AG2/src/* ~/projects/hd61700/src/
```

**Example (Linux/WSL2):**
```bash
cd ports/rp2
export USER_C_MODULES="/home/<user>/projects/hd61700/src/micropython.cmake"
export CFLAGS="-Wno-error=unused-parameter -Wno-error=unused-variable -I/home/<user>/projects/hd61700/src"
make BOARD=RPI_PICO2_W USER_C_MODULES="$USER_C_MODULES" clean
make BOARD=RPI_PICO2_W USER_C_MODULES="$USER_C_MODULES" WERROR=0 -j$(nproc)
# For the plain Pico 2, just swap in BOARD=RPI_PICO2
```

This builds the **PIO-USB host mode** (keyboard on GP4/GP5, USB-C port as a CDC device) by
default (`src/micropython.cmake`'s `option(USE_PIO_USB ... ON)`). See "8. USB Keyboard" in the
[Hardware Guide](hardware_guide_en.md) for wiring.

For the Pico 2 W (`BOARD=RPI_PICO2_W`), **Bluetooth keyboard support (BLE and Classic)** is also
built in by default (`src/micropython.cmake`'s `PB1000_ENABLE_BT` and `PB1000_ENABLE_BT_CLASSIC`,
both ON by default for RPI_PICO2_W and OFF for other boards). It costs about 11 KB of GC heap. To
leave it out, run the cmake configure step separately, as for `USE_PIO_USB=OFF` below, with
`-DPB1000_ENABLE_BT=OFF` (or `-DPB1000_ENABLE_BT_CLASSIC=OFF` to leave out Classic only).

**To build the previous configuration (native USB host only, USB-C port is keyboard-only)**:

**Never pass `CMAKE_ARGS="..."` directly on the `make` command line.** Under GNU Make's
variable-override rules, a command-line assignment to a variable overrides every assignment to
that same variable inside the Makefile for the rest of the run -- including the Makefile's own
`CMAKE_ARGS += ...` lines, which are exactly how `BOARD=`/`USER_C_MODULES=` reach cmake at all.
Passing `CMAKE_ARGS=` on the command line alongside them silently drops `MICROPY_BOARD` and
`USER_C_MODULES` entirely (confirmed 2026-10-18: board selection fell back to the plain
Raspberry Pi Pico's default, RP2040, and `USER_C_MODULES` was treated as empty, producing a
stock MicroPython build with none of PB-1000's own C code in it at all -- the build itself
succeeds with no error, so this is easy to miss until you check the output `.uf2`'s size or the
memory-map printout, where the `FLASH:`/`RAM:` region sizes come out completely different from
an RP2350 build).

For both a fresh and an already-existing `build-<BOARD>/`, always run cmake's configure step as
its own explicit command first, and never use `CMAKE_ARGS` on the `make` invocation that follows:

```bash
cmake -S . -B build-RPI_PICO2_W \
  -DMICROPY_BOARD=RPI_PICO2_W \
  -DMICROPY_BOARD_DIR="$(pwd)/boards/RPI_PICO2_W" \
  -DUSER_C_MODULES="$USER_C_MODULES" \
  -DUSE_PIO_USB=OFF
make BOARD=RPI_PICO2_W USER_C_MODULES="$USER_C_MODULES" WERROR=0 -j$(nproc)
# For the plain Pico 2, swap RPI_PICO2_W for RPI_PICO2 throughout
```

A quick sanity check that the bug above didn't recur: the cmake configure log should show a
non-empty `Found User C Module(s): hd61700_lib, ...` line, and a `Pico W Wi-Fi build support
available.` line should appear if and only if you're building for the Pico 2 W.

Keep `CFLAGS` on a single line as shown above. A multi-line value (with embedded newlines) breaks
cmake's initial compiler-check Makefile generation on a completely fresh build (no existing
`build-<BOARD>/`), failing with a `missing separator` error.

**Do not include `-DCFG_TUSB_MCU=...`, `-DCFG_TUSB_RHPORT1_MODE=(OPT_MODE_HOST|0x0100)`,
`-DCFG_TUH_ENABLED=1`, `-DCFG_TUD_ENABLED=0`, or similar TinyUSB macros in CFLAGS.** All of these
are already set by `src/micropython.cmake`'s `add_compile_definitions()` depending on
`USE_PIO_USB`, so passing them again via CFLAGS is redundant, and on a completely fresh cmake
configure it collides with a macro MicroPython itself defines for the `firmware` target —
`-Werror` then fails the build on files like `py/asmarm.c` with `"CFG_TUSB_MCU" redefined
[-Werror]` (easy to miss if you're reusing an existing build cache, since it only surfaces on a
fresh configure).

**Do not add `-DDEBUG_SKIP_CORE_INIT` to CFLAGS.** It bypasses the
`USB_HOST_SKIP_INIT` cmake option in `src/micropython.cmake` (default OFF,
i.e. real USB host init runs by default), forcing `usb_host.init()` to always
skip the actual `tuh_init()` call. The build and boot still succeed, so this
is easy to miss, but no USB keyboard will ever be recognized.

**CMake caches `CMAKE_C_FLAGS`.** Changing CFLAGS while reusing the same `build-<BOARD>/`
directory has no effect — the old cached value keeps being used. Whenever you change CFLAGS,
`rm -rf build-<BOARD>` first and rebuild.

Native Windows builds are not recommended given the CFLAGS above — use WSL2 with the commands shown.

The output firmware will be located at `build-RPI_PICO2_W/firmware.uf2` (or
`build-RPI_PICO2/firmware.uf2` for the plain Pico 2). When copying it out for flashing, rename it
so it's not confused with builds from other parallel projects, and so the `USE_PIO_USB` setting
it was built with is clear from the filename:

| Board | `USE_PIO_USB=ON` (default) | `USE_PIO_USB=OFF` (previous config) |
| :--- | :--- | :--- |
| Pico 2 W | `firmware/firmware_pb1000_pico2w.uf2` | `firmware/firmware_pb1000_pico2w_native_usb.uf2` |
| Plain Pico 2 | `firmware/firmware_pb1000_pico2.uf2` | `firmware/firmware_pb1000_pico2_native_usb.uf2` |

> See `/home/flex/projects/micropython.pb1000/ports/rp2/bldfrm.sh` (this project's own dedicated
> MicroPython checkout) for this project's actual (environment-specific) build script.

### 5. Building the Waveshare RP2350-PiZero variant (experimental)

A separate, dedicated board from the Pico 2 / Pico 2 W (onboard DVI output, no physical LCD).
Pass `pizero` explicitly to the `bldfrm.sh` script above:

```bash
bash bldfrm.sh pizero
```

Plain `bash bldfrm.sh` (no argument) still builds only the Pico 2 W + Pico 2 pair as before --
unaffected by this. Output: `firmware/firmware_pb1000_pizero.uf2`.

For the variant with the USB keyboard on header pins GP22/GP23, pass `gp22` as a second argument
(output: `firmware/firmware_pb1000_pizero_gp22.uf2`):

```bash
bash bldfrm.sh pizero gp22
```

See [Hardware Guide §10](hardware_guide_en.md#10-waveshare-rp2350-pizero-onboard-dvi-output-experimental)
for details (required linker-script patches, how to connect, current status and known
limitations).

## Flashing

1.  **Enter BOOTSEL mode**: Hold the BOOTSEL button on your Pico 2 (W) while connecting it to your PC via USB.
2.  **Mount**: The Pico 2 will appear as a USB mass storage device named `RPI-RP2`.
3.  **Copy**: Drag and drop the `.uf2` file named per the table above, matching your hardware and
    build, onto the `RPI-RP2` drive. The Pico 2 will reboot automatically.

## Post-Build Setup

Once the firmware is flashed, you need to upload the Python logic and ROM files.

> [!IMPORTANT]
> With the default build (`USE_PIO_USB=ON`), the Pico's own USB-C port runs as a CDC device, so
> `mpremote connect /dev/ttyACM0` (`COMx` on Windows) connects directly over a single USB-C
> cable. With a `USE_PIO_USB=OFF` build, the Pico's USB port is **host-only**
> (`CFG_TUD_ENABLED=0`), so `mpremote` cannot connect over it. In that case, wire a
> USB-to-serial adapter to **GP0/GP1 (UART0 REPL)** and connect to that serial port explicitly
> (e.g. `/dev/ttyUSB0`, `COMx` on Windows) — see "UART and Serial" in the
> [Hardware Guide](hardware_guide_en.md) for wiring. Read `mpremote connect /dev/ttyACM0` below
> as `mpremote connect /dev/ttyUSB0` for a `USE_PIO_USB=OFF` build.

1.  **Install mpremote**:
    ```bash
    pip install mpremote
    ```
2.  **Upload Python files**:

    ```bash
    cd PB-1000_emu_AG2/mp
    mpremote connect /dev/ttyACM0 fs cp * :
    ```

3.  **Upload ROMs**:
    ```bash
    # Create roms directory on Pico
    mpremote connect /dev/ttyACM0 fs mkdir :roms
    # Upload ROM files (rom0.bin, rom1.bin)
    cd ../roms
    mpremote connect /dev/ttyACM0 fs cp *.bin :roms/
    ```

## Troubleshooting

- **"micropython.cmake not found"**: Double-check the absolute path in `USER_C_MODULES`.
- **"arm-none-eabi-gcc not found"**: Ensure the toolchain is in your `PATH`.
- **Build hangs (WSL2)**: Ensure you are building on the Linux file system (`~/...`), not on a mounted Windows drive (`/mnt/c/...`), as the latter is much slower and can cause issues with git submodules.
