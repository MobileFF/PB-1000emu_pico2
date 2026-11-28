"""
Emulator menu: Bluetooth keyboard category and the pairing screen.

Loaded on demand from emulator_menu.py (Win+F7 > Bluetooth), and from
emulator_menu.show_bt_pairing() for [bluetooth] pair_on_boot.
"""
import time
import gc

from draw_text import draw_text as _draw_text
from hdmi_menu_mirror import hdmi_flush
from emulator_menu import _BG, _FG, _HDR, _FTR, _WARN, _S_ON, _FTR as _DIM, _confirm

import bt_keyboard

_TOAST_MS = 3000


def _toast_fn(system):
    if system is None:
        return None
    return lambda text: system.set_status(text, _TOAST_MS)


def build_items():
    kbd = bt_keyboard.get()
    name = kbd.connected_name if kbd is not None else None
    items = [
        {'id': 'bt_status',
         'label': ("Connected: %s" % name) if name else "Not connected",
         'badge': "ON" if kbd is not None else "OFF",
         'badge_color': _S_ON if kbd is not None else _DIM},
        {'id': 'bt_pair', 'label': 'Pair New Keyboard'},
        {'type': 'separator'},
    ]
    kbs = kbd.keyboards() if kbd is not None else bt_keyboard.saved_keyboards()
    for i, (kname, addr) in enumerate(kbs):
        items.append({'id': 'bt_rm%d' % i, 'label': 'Remove ' + kname,
                      'badge': addr[-5:], 'badge_color': _DIM})
    if not kbs:
        items.append({'id': 'bt_none', 'label': '(no keyboards remembered)'})
    return items


def dispatch(item_id, system, display):
    if item_id == 'bt_pair':
        try:
            kbd = bt_keyboard.start_on_demand(on_event=_toast_fn(system))
        except Exception as e:
            return "Bluetooth start failed: %s" % e, False
        return run_pairing_screen(display, kbd), False
    if item_id.startswith('bt_rm'):
        idx = int(item_id[5:])
        kbd = bt_keyboard.get()
        kbs = kbd.keyboards() if kbd is not None else bt_keyboard.saved_keyboards()
        if idx >= len(kbs):
            return "", False
        if not _confirm(display, "Remove keyboard?", kbs[idx][0]):
            return "", False
        bt_keyboard.remove_saved(idx)
        gc.collect()
        return "Removed: %s" % kbs[idx][0], False
    return "", False


def _status_line(kbd):
    name = kbd.peer_name or "keyboard"
    if kbd.classic_state == 2:          # Classic keyboard: connecting/pairing
        if kbd.pin is not None or kbd.passkey is not None:
            return "Type the code on %s" % name
        return "Connecting to %s..." % name
    st = kbd.state
    if st == bt_keyboard.SCANNING:
        return "Searching for a keyboard..."
    if st == bt_keyboard.CONNECTING:
        return "Connecting to %s..." % name
    if st == bt_keyboard.PAIRING:
        if kbd.passkey is not None:
            return "Type the passkey on %s" % name
        return "Pairing with %s..." % name
    if st in (bt_keyboard.DISCOVERING, bt_keyboard.SUBSCRIBING):
        return "Setting up %s..." % name
    return "Waiting..."


def run_pairing_screen(display, kbd, timeout_ms=bt_keyboard.PAIRING_TIMEOUT_MS,
                       accept_known=False):
    """Full-screen pairing UI. Returns a one-line result message.
    ESC cancels (from a USB keyboard; a Bluetooth keyboard is disconnected
    while pairing a new one). accept_known=True (boot): a remembered
    keyboard reconnecting also closes the screen."""
    import hd61700
    W, H = display.width, display.height

    display.fill_rect(0, 0, W, H, _BG)
    _draw_text(display, 4, 4, "-- BLUETOOTH KEYBOARD PAIRING --", _HDR)
    _draw_text(display, 4, 24, "1. Put the keyboard in pairing mode", _FG)
    _draw_text(display, 4, 34, "   (usually: hold its connect key", _FG)
    _draw_text(display, 4, 44, "   for about 3 seconds).", _FG)
    _draw_text(display, 4, 58, "2. If a code appears, type it on", _FG)
    _draw_text(display, 4, 68, "   the keyboard, then press Enter.", _FG)
    if accept_known:
        _draw_text(display, 4, 78, "A paired keyboard: just press a key.", _FG)
    _draw_text(display, 4, H - 10, "ESC:cancel", _FTR)

    kbd.start_pairing(timeout_ms, accept_known)
    t0 = time.ticks_ms()
    shown = None
    prev_sc = -1
    while True:
        if not kbd.pairing:
            break
        left = max(0, (timeout_ms - time.ticks_diff(time.ticks_ms(), t0)) // 1000)
        pk = kbd.passkey
        pin = kbd.pin
        view = (_status_line(kbd), pk, pin, left)
        if view != shown:
            shown = view
            display.fill_rect(0, 90, W, 60, _BG)
            _draw_text(display, 4, 92, view[0], _FG)
            if pk is not None:
                _draw_text(display, 4, 110, "Passkey:", _FG)
                _draw_text(display, 84, 110, " ".join("%06d" % pk), _S_ON)
            elif pin is not None:
                _draw_text(display, 4, 110, "PIN:", _FG)
                _draw_text(display, 84, 110, " ".join(pin), _S_ON)
            _draw_text(display, 4, 134, "Time left: %d s" % left, _DIM)
        sc = hd61700.get_last_key()
        if sc != prev_sc:
            prev_sc = sc
            if sc == 0x29:   # ESC
                kbd.cancel_pairing()
                return "Pairing cancelled"
        hdmi_flush(display)
        time.sleep_ms(50)

    if kbd.last_paired:
        msg = "Paired: %s" % kbd.last_paired
        color = _S_ON
    elif kbd.message.startswith("Connected"):
        msg = kbd.message        # a remembered keyboard came back (boot)
        color = _S_ON
    else:
        msg = kbd.message or "No keyboard was paired"
        color = _WARN
    display.fill_rect(0, 90, W, 60, _BG)
    _draw_text(display, 4, 92, msg, color)
    hdmi_flush(display)
    time.sleep_ms(2000)
    return msg
