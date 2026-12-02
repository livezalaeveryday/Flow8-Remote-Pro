import http.server
import socket
import os
import sys
import json
import time
import math
import threading
import queue
import ctypes
import struct

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

PORT = 8844

# Support both normal Python script and PyInstaller frozen .exe
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
    BUNDLE_DIR = getattr(sys, "_MEIPASS", APP_DIR)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
    BUNDLE_DIR = APP_DIR

SESSION_FILE = os.path.join(APP_DIR, "live_session.json")

# -----------------------------------------------------------------------------
# DEFAULT INITIAL MIXER SESSION STATE
# -----------------------------------------------------------------------------
GEQ_BASE_FREQS = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]

def create_default_session():
    channels = [
        {"id": 0, "name": "DYN-MIC", "gain": 40.0, "lowcut": 80.0, "hpfOn": False, "comp": 0.0, "pan": 64, "mute": False, "solo": False, "phantom": False, "busSends": {"main": 100, "mon1": 77, "mon2": 77, "fx1": 64, "fx2": 64}, "peqFreq": [100, 2000, 5000, 11290], "peqQ": [1.0, 0.8, 0.8, 1.0], "peqGain": [0.0, 0.0, 0.0, 0.0], "peqType": ["lowshelf", "peak", "peak", "hishelf"], "peqBypass": [False, False, False, False]},
        {"id": 1, "name": "C-MIC", "gain": 40.0, "lowcut": 80.0, "hpfOn": False, "comp": 0.0, "pan": 64, "mute": False, "solo": False, "phantom": True, "busSends": {"main": 100, "mon1": 77, "mon2": 77, "fx1": 64, "fx2": 64}, "peqFreq": [100, 1000, 2610, 11290], "peqQ": [1.0, 0.8, 0.8, 1.0], "peqGain": [0.0, 0.0, 0.0, 0.0], "peqType": ["lowshelf", "peak", "peak", "hishelf"], "peqBypass": [False, False, False, False]},
        {"id": 2, "name": "COMBO 3", "gain": 0.0, "lowcut": 80.0, "hpfOn": False, "comp": 0.0, "pan": 64, "mute": False, "solo": False, "phantom": False, "busSends": {"main": 100, "mon1": 77, "mon2": 77, "fx1": 64, "fx2": 64}, "peqFreq": [100, 1000, 2610, 11290], "peqQ": [1.0, 0.8, 0.8, 1.0], "peqGain": [0.0, 0.0, 0.0, 0.0], "peqType": ["lowshelf", "peak", "peak", "hishelf"], "peqBypass": [False, False, False, False]},
        {"id": 3, "name": "COMBO 4", "gain": 0.0, "lowcut": 80.0, "hpfOn": False, "comp": 0.0, "pan": 64, "mute": False, "solo": False, "phantom": False, "busSends": {"main": 100, "mon1": 77, "mon2": 77, "fx1": 64, "fx2": 64}, "peqFreq": [100, 1000, 2610, 11290], "peqQ": [1.0, 0.8, 0.8, 1.0], "peqGain": [0.0, 0.0, 0.0, 0.0], "peqType": ["lowshelf", "peak", "peak", "hishelf"], "peqBypass": [False, False, False, False]},
        {"id": 4, "name": "LINE 5/6", "gain": 0.0, "lowcut": 80.0, "hpfOn": False, "comp": 0.0, "pan": 64, "mute": False, "solo": False, "phantom": False, "busSends": {"main": 100, "mon1": 77, "mon2": 77, "fx1": 64, "fx2": 64}, "peqFreq": [100, 1000, 2610, 11290], "peqQ": [1.0, 0.8, 0.8, 1.0], "peqGain": [0.0, 0.0, 0.0, 0.0], "peqType": ["lowshelf", "peak", "peak", "hishelf"], "peqBypass": [False, False, False, False]},
        {"id": 5, "name": "LINE 7/8", "gain": 0.0, "lowcut": 80.0, "hpfOn": False, "comp": 0.0, "pan": 64, "mute": False, "solo": False, "phantom": False, "busSends": {"main": 100, "mon1": 77, "mon2": 77, "fx1": 64, "fx2": 64}, "peqFreq": [100, 1000, 2610, 11290], "peqQ": [1.0, 0.8, 0.8, 1.0], "peqGain": [0.0, 0.0, 0.0, 0.0], "peqType": ["lowshelf", "peak", "peak", "hishelf"], "peqBypass": [False, False, False, False]},
        {"id": 6, "name": "USB / BT", "gain": 0.0, "lowcut": 80.0, "hpfOn": False, "comp": 0.0, "pan": 64, "mute": False, "solo": False, "phantom": False, "busSends": {"main": 100, "mon1": 77, "mon2": 77, "fx1": 64, "fx2": 64}, "peqFreq": [100, 1000, 2610, 11290], "peqQ": [1.0, 0.8, 0.8, 1.0], "peqGain": [0.0, 0.0, 0.0, 0.0], "peqType": ["lowshelf", "peak", "peak", "hishelf"], "peqBypass": [False, False, False, False]}
    ]
    master_buses = {
        "main": {"level": 100, "limiterdB": 0.0, "pandB": 0.0, "delay": 0.0, "mute": False, "geqFreq": list(GEQ_BASE_FREQS), "geqGain": [0.0]*9, "geqQ": [1.0]*9},
        "mon1": {"level": 77, "limiterdB": 0.0, "pandB": 0.0, "delay": 0.0, "mute": False, "geqFreq": list(GEQ_BASE_FREQS), "geqGain": [0.0]*9, "geqQ": [1.0]*9},
        "mon2": {"level": 77, "limiterdB": 0.0, "pandB": 0.0, "delay": 0.0, "mute": False, "geqFreq": list(GEQ_BASE_FREQS), "geqGain": [0.0]*9, "geqQ": [1.0]*9},
        "fx1": {"level": 100, "mute": False},
        "fx2": {"level": 100, "mute": False}
    }
    fx_state = {
        "fx1": {"presetIdx": 0, "param1": 50, "param2Idx": 0, "pan": 64, "levelMain": 100, "levelMon1": 77, "levelMon2": 77, "mute": False},
        "fx2": {"presetIdx": 0, "param1": 50, "param2Idx": 0, "tempoMs": 500, "bpm": 120.0, "pan": 64, "levelMain": 100, "levelMon1": 77, "levelMon2": 77, "mute": False}
    }
    return {
        "version": 1,
        "currentBus": "main",
        "channels": channels,
        "masterBuses": master_buses,
        "fxState": fx_state
    }

session_lock = threading.Lock()
if os.path.exists(SESSION_FILE):
    try:
        with open(SESSION_FILE, "r", encoding="utf-8") as f:
            live_session = json.load(f)
    except Exception as e:
        print(f"Error loading session, resetting: {e}")
        live_session = create_default_session()
else:
    live_session = create_default_session()

def save_session():
    with session_lock:
        try:
            with open(SESSION_FILE + ".tmp", "w", encoding="utf-8") as f:
                json.dump(live_session, f, indent=2)
            os.replace(SESSION_FILE + ".tmp", SESSION_FILE)
        except Exception as e:
            print(f"Failed to save session: {e}")

# -----------------------------------------------------------------------------
# REAL-TIME SSE (SERVER-SENT EVENTS) BROADCASTER
# -----------------------------------------------------------------------------
sse_subscribers = []
sse_lock = threading.Lock()

def broadcast_sse(event_dict, exclude_clientId=None):
    payload = f"data: {json.dumps(event_dict)}\n\n".encode("utf-8")
    dead_clients = []
    with sse_lock:
        for q, client_id in sse_subscribers:
            if exclude_clientId and client_id == exclude_clientId:
                continue
            try:
                q.put_nowait(payload)
            except Exception:
                dead_clients.append((q, client_id))
        for item in dead_clients:
            if item in sse_subscribers:
                sse_subscribers.remove(item)

# -----------------------------------------------------------------------------
# NATIVE WINDOWS WINMM.DLL USB MIDI ENGINE (ZERO EXTERNAL DEPENDENCIES)
# -----------------------------------------------------------------------------
MIM_DATA = 0x3C3
MIM_LONGDATA = 0x3C4
CALLBACK_FUNCTION = 0x00030000

class MIDIOUTCAPSW(ctypes.Structure):
    _fields_ = [
        ("wMid", ctypes.c_uint16),
        ("wPid", ctypes.c_uint16),
        ("vDriverVersion", ctypes.c_uint32),
        ("szPname", ctypes.c_wchar * 32),
        ("wTechnology", ctypes.c_uint16),
        ("wVoices", ctypes.c_uint16),
        ("wNotes", ctypes.c_uint16),
        ("wChannelMask", ctypes.c_uint16),
        ("dwSupport", ctypes.c_uint32),
    ]

class MIDIINCAPSW(ctypes.Structure):
    _fields_ = [
        ("wMid", ctypes.c_uint16),
        ("wPid", ctypes.c_uint16),
        ("vDriverVersion", ctypes.c_uint32),
        ("szPname", ctypes.c_wchar * 32),
        ("dwSupport", ctypes.c_uint32),
    ]

class MIDIHDR(ctypes.Structure):
    _fields_ = [
        ("lpData", ctypes.c_void_p),
        ("dwBufferLength", ctypes.c_uint32),
        ("dwBytesRecorded", ctypes.c_uint32),
        ("dwUser", ctypes.c_size_t),
        ("dwFlags", ctypes.c_uint32),
        ("lpNext", ctypes.c_void_p),
        ("reserved", ctypes.c_size_t),
        ("dwOffset", ctypes.c_uint32),
        ("dwReserved", ctypes.c_size_t * 8),
    ]

MIDIINPROC = ctypes.WINFUNCTYPE(
    None,
    ctypes.c_void_p,
    ctypes.c_uint32,
    ctypes.c_size_t,
    ctypes.c_size_t,
    ctypes.c_size_t,
)

def sysex_db_to_ui_fader(db_val):
    """Exact Behringer FLOW 8 firmware (0x1a50c..0x1a538) float32 dB -> 0..127 MIDI fader."""
    if math.isnan(db_val) or db_val <= -70.0:
        if math.isnan(db_val) or db_val <= -140.0:
            return 0, -144.0
        return 1, round(float(db_val), 2)
    ui_val = max(1, min(127, int(round(((float(db_val) + 70.0) / 80.0) * 127.0))))
    return ui_val, round(float(db_val), 2)

class NativeFlow8MidiEngine:
    def __init__(self):
        self.winmm = ctypes.windll.winmm if sys.platform == "win32" else None
        if self.winmm:
            self.winmm.midiInPrepareHeader.argtypes = [ctypes.c_void_p, ctypes.POINTER(MIDIHDR), ctypes.c_uint32]
            self.winmm.midiInPrepareHeader.restype = ctypes.c_uint32
            self.winmm.midiInAddBuffer.argtypes = [ctypes.c_void_p, ctypes.POINTER(MIDIHDR), ctypes.c_uint32]
            self.winmm.midiInAddBuffer.restype = ctypes.c_uint32
            self.winmm.midiInUnprepareHeader.argtypes = [ctypes.c_void_p, ctypes.POINTER(MIDIHDR), ctypes.c_uint32]
            self.winmm.midiInUnprepareHeader.restype = ctypes.c_uint32
            self.winmm.midiInReset.argtypes = [ctypes.c_void_p]
            self.winmm.midiInReset.restype = ctypes.c_uint32
        self.lock = threading.Lock()
        self.h_out = ctypes.c_void_p(0)
        self.h_in = ctypes.c_void_p(0)
        self.out_name = ""
        self.in_name = ""
        self.connected = False
        self._closing_in = False
        self._sysex_bufs = []
        self._sysex_hdrs = []
        self._sysex_queue = queue.Queue()
        self._first_dump_done = False
        self._force_full_sync = True
        self._last_ui_action_time = 0.0
        self.sysex_dumps_received = 0
        self._cb_ref = MIDIINPROC(self._midi_in_callback) if self.winmm else None
        self._sysex_worker = threading.Thread(target=self._sysex_worker_loop, daemon=True)
        self._sysex_worker.start()

    def _midi_in_callback(self, h_midi_in, w_msg, dw_instance, dw_param1, dw_param2):
        if w_msg == MIM_DATA:
            status_byte = dw_param1 & 0xFF
            data1 = (dw_param1 >> 8) & 0x7F
            data2 = (dw_param1 >> 16) & 0x7F
            status_hi = status_byte & 0xF0
            ch = status_byte & 0x0F
            if status_hi == 0xB0:
                self._handle_incoming_cc(ch, data1, data2)
        elif w_msg == MIM_LONGDATA:
            if not dw_param1 or self._closing_in:
                return
            try:
                hdr = ctypes.cast(dw_param1, ctypes.POINTER(MIDIHDR)).contents
                n_bytes = int(hdr.dwBytesRecorded)
                buf_idx = int(hdr.dwUser)
                raw = ctypes.string_at(hdr.lpData, n_bytes) if n_bytes > 0 else b""
                self._sysex_queue.put_nowait((buf_idx, raw))
            except Exception:
                pass

    def _sysex_worker_loop(self):
        while True:
            try:
                buf_idx, raw_bytes = self._sysex_queue.get()
                if len(raw_bytes) >= 2600 and raw_bytes[0] == 0xF0:
                    try:
                        self._handle_incoming_sysex(raw_bytes)
                    except Exception:
                        pass
                # Re-queue MIDIHDR buffer for next SysEx reception
                if not self._closing_in and self.winmm:
                    with self.lock:
                        if self.h_in.value and 0 <= buf_idx < len(self._sysex_hdrs):
                            hdr = self._sysex_hdrs[buf_idx]
                            hdr.dwBytesRecorded = 0
                            self.winmm.midiInAddBuffer(self.h_in, ctypes.byref(hdr), ctypes.sizeof(MIDIHDR))
            except Exception:
                pass

    def _handle_incoming_sysex(self, sysex_bytes):
        """
        Unpack 3068-byte Behringer FLOW 8 hardware snapshot SysEx dump (F0 00 20 32 21 ... F7)
        triggered by BLE 0x4B command (firmware 0x1aa30..0x1ae90), update live_session,
        and broadcast real-time SSE fader/mute/solo changes to UI clients.
        """
        if len(sysex_bytes) < 3060 or sysex_bytes[:5] != b"\xf0\x00\x20\x32\x21" or sysex_bytes[-1] != 0xF7:
            return
        payload = sysex_bytes[5:-1]
        out = bytearray()
        for i in range(0, len(payload), 7):
            msb = payload[i]
            chunk = payload[i + 1 : i + 7]
            for k, b in enumerate(chunk):
                out.append(b | (((msb >> k) & 1) << 7))

        if len(out) < 16 + 0xA28 or out[0:4] != b"FLOW":
            return

        snap = out[16 : 16 + 0xA28]
        self.sysex_dumps_received += 1
        try:
            ble_engine.packets_received += 1
        except Exception:
            pass

        force_full = self._force_full_sync or (not self._first_dump_done)
        # Skip applying hardware poll for 0.65s right after user drags a UI fader so we never fight mouse drag
        if not force_full and (time.time() - self._last_ui_action_time) < 0.65:
            return

        BUS_ID_MAP = {"main": 0x0F, "mon1": 0x0A, "mon2": 0x0B, "fx1": 0x0C, "fx2": 0x0D}
        events_to_send = []

        with session_lock:
            # 1. Channel Faders (ch 0..6 across all 5 buses) & Mutes & Solos & Pan
            for ch in range(7):
                c_obj = live_session["channels"][ch]
                for bus_name, bus_id in BUS_ID_MAP.items():
                    off = 8 + (ch * 16 + bus_id) * 4
                    db_raw = struct.unpack_from("<f", snap, off)[0]
                    ui_val, db_val = sysex_db_to_ui_fader(db_raw)
                    old_val = c_obj["busSends"].get(bus_name, 100)
                    if force_full or ui_val != old_val:
                        c_obj["busSends"][bus_name] = ui_val
                        events_to_send.append({
                            "action": "setFader",
                            "channel": ch,
                            "bus": bus_name,
                            "value": ui_val,
                            "db": db_val,
                            "clientId": "hardware_ble",
                            "isLocalhost": True,
                            "source": "hardware",
                        })

                # Channel Mute (snap[0x408 + ch])
                muted = bool(snap[0x408 + ch])
                if force_full or muted != bool(c_obj.get("mute", False)):
                    c_obj["mute"] = muted
                    events_to_send.append({
                        "action": "setMute",
                        "channel": ch,
                        "value": muted,
                        "clientId": "hardware_ble",
                        "isLocalhost": True,
                        "source": "hardware",
                    })

                # Channel Solo (snap[0x418 + ch])
                solo = bool(snap[0x418 + ch])
                if force_full or solo != bool(c_obj.get("solo", False)):
                    c_obj["solo"] = solo
                    events_to_send.append({
                        "action": "setSolo",
                        "channel": ch,
                        "value": solo,
                        "clientId": "hardware_ble",
                        "isLocalhost": True,
                        "source": "hardware",
                    })

                # Channel Pan (snap[0x61C + ch * 0x38 + 0x0C])
                c_off = 0x61C + ch * 0x38
                pan_f = struct.unpack_from("<f", snap, c_off + 0x0C)[0]
                if not math.isnan(pan_f):
                    pan_ui = max(0, min(127, int(round(((max(-10.0, min(10.0, pan_f)) + 10.0) / 20.0) * 127.0))))
                    old_pan = int(c_obj.get("pan", 64))
                    if force_full or abs(pan_ui - old_pan) >= 1:
                        c_obj["pan"] = pan_ui
                        events_to_send.append({
                            "action": "setPan",
                            "channel": ch,
                            "value": pan_ui,
                            "clientId": "hardware_ble",
                            "isLocalhost": True,
                            "source": "hardware",
                        })

            # 2. Master Bus Faders & Master Bus Mutes
            for bus_name, bus_id in BUS_ID_MAP.items():
                if bus_name not in live_session["masterBuses"]:
                    continue
                m_obj = live_session["masterBuses"][bus_name]
                off = 8 + (bus_id * 16 + bus_id) * 4
                db_raw = struct.unpack_from("<f", snap, off)[0]
                ui_val, db_val = sysex_db_to_ui_fader(db_raw)
                old_val = m_obj.get("level", 100)
                if force_full or ui_val != old_val:
                    m_obj["level"] = ui_val
                    events_to_send.append({
                        "action": "setMasterFader",
                        "bus": bus_name,
                        "value": ui_val,
                        "db": db_val,
                        "clientId": "hardware_ble",
                        "isLocalhost": True,
                        "source": "hardware",
                    })

                m_muted = bool(snap[0x408 + bus_id])
                if force_full or m_muted != bool(m_obj.get("mute", False)):
                    m_obj["mute"] = m_muted
                    events_to_send.append({
                        "action": "setMasterMute",
                        "bus": bus_name,
                        "value": m_muted,
                        "clientId": "hardware_ble",
                        "isLocalhost": True,
                        "source": "hardware",
                    })

        self._force_full_sync = False
        self._first_dump_done = True

        if events_to_send:
            for ev in events_to_send:
                broadcast_sse(ev)
            save_session()

    def request_hardware_dump(self):
        """Request immediate full hardware state dump over BLE 0x4B -> USB MIDI SysEx."""
        self._force_full_sync = True
        try:
            ble_engine.request_midi_dump()
        except Exception:
            pass

    def _handle_incoming_cc(self, ch, cc, val):
        # Hardware FLOW 8 knob/fader moved -> update live_session & broadcast SSE
        evt = None
        with session_lock:
            if 0 <= ch < 7:
                c = live_session["channels"][ch]
                if cc == 7:
                    c["busSends"]["main"] = val
                    evt = {"action": "setFader", "channel": ch, "bus": "main", "value": val, "source": "hardware"}
                elif cc == 14:
                    c["busSends"]["mon1"] = val
                    evt = {"action": "setFader", "channel": ch, "bus": "mon1", "value": val, "source": "hardware"}
                elif cc == 15:
                    c["busSends"]["mon2"] = val
                    evt = {"action": "setFader", "channel": ch, "bus": "mon2", "value": val, "source": "hardware"}
                elif cc == 16:
                    c["busSends"]["fx1"] = val
                    evt = {"action": "setFader", "channel": ch, "bus": "fx1", "value": val, "source": "hardware"}
                elif cc == 17:
                    c["busSends"]["fx2"] = val
                    evt = {"action": "setFader", "channel": ch, "bus": "fx2", "value": val, "source": "hardware"}
                elif cc == 5:
                    m = val >= 64
                    c["mute"] = m
                    evt = {"action": "setMute", "channel": ch, "value": m, "source": "hardware"}
                elif cc == 6:
                    s = val >= 64
                    c["solo"] = s
                    evt = {"action": "setSolo", "channel": ch, "value": s, "source": "hardware"}
                elif cc == 10:
                    c["pan"] = val
                    evt = {"action": "setPan", "channel": ch, "value": val, "source": "hardware"}
            elif 7 <= ch <= 11:
                bus_names = {7: "main", 8: "mon1", 9: "mon2", 10: "fx1", 11: "fx2"}
                bus = bus_names.get(ch, "main")
                if bus in live_session["masterBuses"]:
                    if cc == 7:
                        live_session["masterBuses"][bus]["level"] = val
                        evt = {"action": "setMasterFader", "bus": bus, "value": val, "source": "hardware"}
                    elif cc == 5:
                        m = val >= 64
                        live_session["masterBuses"][bus]["mute"] = m
                        evt = {"action": "setMasterMute", "bus": bus, "value": m, "source": "hardware"}
        if evt:
            broadcast_sse(evt)

    def scan_and_connect(self):
        if not self.winmm:
            return False
        with self.lock:
            # Verify existing connection is still present in device list
            found_out_idx = -1
            found_out_name = ""
            num_out = self.winmm.midiOutGetNumDevs()
            for i in range(num_out):
                caps = MIDIOUTCAPSW()
                if self.winmm.midiOutGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
                    if "FLOW 8" in caps.szPname.upper() or "FLOW8" in caps.szPname.upper():
                        found_out_idx = i
                        found_out_name = caps.szPname
                        break

            if found_out_idx == -1:
                if self.connected:
                    self._close_locked()
                return False

            if self.connected and self.h_out.value:
                return True

            # Open MIDI OUT
            h_out = ctypes.c_void_p(0)
            res_out = self.winmm.midiOutOpen(ctypes.byref(h_out), found_out_idx, 0, 0, 0)
            if res_out == 0 and h_out.value:
                self.h_out = h_out
                self.out_name = found_out_name
                self.connected = True
                print(f"  [USB MIDI] Connected Output: {self.out_name} (dev {found_out_idx})")
            else:
                self.connected = False
                return False

            # Also try opening MIDI IN with 4x 8192-byte SysEx MIDIHDR buffers
            num_in = self.winmm.midiInGetNumDevs()
            for i in range(num_in):
                caps = MIDIINCAPSW()
                if self.winmm.midiInGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)) == 0:
                    if "FLOW 8" in caps.szPname.upper() or "FLOW8" in caps.szPname.upper():
                        h_in = ctypes.c_void_p(0)
                        self._closing_in = False
                        res_in = self.winmm.midiInOpen(
                            ctypes.byref(h_in), i, self._cb_ref, 0, CALLBACK_FUNCTION
                        )
                        if res_in == 0 and h_in.value:
                            self.h_in = h_in
                            self.in_name = caps.szPname
                            self._sysex_bufs = []
                            self._sysex_hdrs = []
                            for b_idx in range(4):
                                raw_buf = ctypes.create_string_buffer(8192)
                                hdr = MIDIHDR()
                                hdr.lpData = ctypes.cast(raw_buf, ctypes.c_void_p).value
                                hdr.dwBufferLength = 8192
                                hdr.dwBytesRecorded = 0
                                hdr.dwUser = b_idx
                                hdr.dwFlags = 0
                                self.winmm.midiInPrepareHeader(self.h_in, ctypes.byref(hdr), ctypes.sizeof(MIDIHDR))
                                self.winmm.midiInAddBuffer(self.h_in, ctypes.byref(hdr), ctypes.sizeof(MIDIHDR))
                                self._sysex_bufs.append(raw_buf)
                                self._sysex_hdrs.append(hdr)
                            self.winmm.midiInStart(self.h_in)
                            self._force_full_sync = True
                            print(f"  [USB MIDI] Connected Input : {self.in_name} (dev {i}, SysEx Ready)")
                        break
            return True

    def _close_locked(self):
        if self.winmm:
            if self.h_in.value:
                self._closing_in = True
                try:
                    self.winmm.midiInReset(self.h_in)
                    self.winmm.midiInStop(self.h_in)
                    for hdr in self._sysex_hdrs:
                        try:
                            self.winmm.midiInUnprepareHeader(self.h_in, ctypes.byref(hdr), ctypes.sizeof(MIDIHDR))
                        except Exception:
                            pass
                    self.winmm.midiInClose(self.h_in)
                except Exception:
                    pass
                self._sysex_hdrs = []
                self._sysex_bufs = []
                self.h_in = ctypes.c_void_p(0)
            if self.h_out.value:
                try:
                    self.winmm.midiOutClose(self.h_out)
                except Exception:
                    pass
                self.h_out = ctypes.c_void_p(0)
        self.connected = False
        self.out_name = ""
        self.in_name = ""

    def close(self):
        with self.lock:
            self._close_locked()

    def send_short(self, status, data1, data2=0):
        if not self.winmm:
            return False
        with self.lock:
            if not self.connected or not self.h_out.value:
                return False
            dw_msg = (status & 0xFF) | ((data1 & 0x7F) << 8) | ((data2 & 0x7F) << 16)
            res = self.winmm.midiOutShortMsg(self.h_out, dw_msg)
            if res != 0:
                self._close_locked()
                return False
            return True

    def send_cc(self, channel_1based, cc, value):
        ch = max(0, min(15, int(channel_1based) - 1))
        cc_val = max(0, min(127, int(round(cc))))
        v_val = max(0, min(127, int(round(value))))
        return self.send_short(0xB0 | ch, cc_val, v_val)

    def send_pc(self, channel_1based, program_0based):
        ch = max(0, min(15, int(channel_1based) - 1))
        prog = max(0, min(127, int(round(program_0based))))
        return self.send_short(0xC0 | ch, prog, 0)

midi_engine = NativeFlow8MidiEngine()

def db_to_eq_raw(db_val):
    clamped = max(-15.0, min(15.0, float(db_val)))
    return int(round(((clamped + 15.0) / 30.0) * 127.0))

def freq_to_midi_raw(freq):
    f = max(20.0, min(20000.0, float(freq)))
    norm = (math.log10(f) - math.log10(20.0)) / (math.log10(20000.0) - math.log10(20.0))
    return max(0, min(127, int(round(norm * 127.0))))

def q_to_midi_raw(q):
    q_clamped = max(0.1, min(10.0, float(q)))
    norm = (q_clamped - 0.1) / 9.9
    return max(0, min(127, int(round(norm * 127.0))))

BUS_SEND_CC_MAP = {"main": 7, "mon1": 14, "mon2": 15, "fx1": 16, "fx2": 17}
MASTER_BUS_CH_MAP = {"main": 8, "mon1": 9, "mon2": 10, "fx1": 11, "fx2": 12}

def apply_action_to_hardware_midi(msg):
    """Translates UI/LAN action into exact Behringer FLOW 8 v11748 MIDI CCs."""
    if not midi_engine.connected:
        return
    action = msg.get("action")
    if action == "setFader":
        ch = int(msg.get("channel", 0)) + 1
        bus = msg.get("bus", "main")
        val = int(msg.get("value", 100))
        cc = BUS_SEND_CC_MAP.get(bus, 7)
        midi_engine.send_cc(ch, cc, val)

    elif action == "setMasterFader":
        bus = msg.get("bus", "main")
        val = int(msg.get("value", 100))
        bus_ch = MASTER_BUS_CH_MAP.get(bus, 8)
        midi_engine.send_cc(bus_ch, 7, val)

    elif action == "setPan":
        ch = int(msg.get("channel", 0)) + 1
        val = int(msg.get("value", 64))
        midi_engine.send_cc(ch, 10, val)

    elif action == "setMute":
        ch = int(msg.get("channel", 0)) + 1
        val = 127 if msg.get("value") else 0
        midi_engine.send_cc(ch, 5, val)

    elif action == "setMasterMute":
        bus = msg.get("bus", "main")
        bus_ch = MASTER_BUS_CH_MAP.get(bus, 8)
        val = 127 if msg.get("value") else 0
        midi_engine.send_cc(bus_ch, 5, val)

    elif action == "setSolo":
        ch = int(msg.get("channel", 0)) + 1
        val = 127 if msg.get("value") else 0
        midi_engine.send_cc(ch, 6, val)

    elif action == "setGain":
        ch = int(msg.get("channel", 0)) + 1
        gain_db = float(msg.get("value", 0.0))
        raw = int(round(((gain_db + 20.0) / 80.0) * 127.0))
        midi_engine.send_cc(ch, 8, raw)

    elif action == "setComp":
        ch = int(msg.get("channel", 0)) + 1
        comp_db = float(msg.get("value", 0.0))
        comp_pct = int(round((abs(comp_db) / 30.0) * 100.0))
        midi_engine.send_cc(ch, 11, comp_pct)

    elif action == "setHPF":
        ch = int(msg.get("channel", 0)) + 1
        on = bool(msg.get("value", False))
        cut = float(msg.get("lowcut", 80.0))
        if not on:
            midi_engine.send_cc(ch, 9, 0)
        else:
            raw = max(1, min(127, int(round(((cut - 20.0) / 580.0) * 127.0))))
            midi_engine.send_cc(ch, 9, raw)

    elif action == "set48V":
        ch = int(msg.get("channel", 0)) + 1
        val = 127 if msg.get("value") else 0
        midi_engine.send_cc(ch, 12, val)

    elif action == "setEqBand":
        ch = int(msg.get("channel", 0)) + 1
        b_idx = int(msg.get("bandIndex", 0))
        if "gain" in msg:
            midi_engine.send_cc(ch, 1 + b_idx, db_to_eq_raw(msg["gain"]))
        if "freq" in msg:
            midi_engine.send_cc(ch, 21 + b_idx, freq_to_midi_raw(msg["freq"]))
        if "q" in msg:
            midi_engine.send_cc(ch, 31 + b_idx, q_to_midi_raw(msg["q"]))

    elif action == "setGeqBand":
        bus = msg.get("bus", "main")
        bus_ch = MASTER_BUS_CH_MAP.get(bus, 8)
        b_idx = int(msg.get("bandIndex", 0))
        if "gain" in msg:
            midi_engine.send_cc(bus_ch, 11 + b_idx, db_to_eq_raw(msg["gain"]))
        if "freq" in msg:
            midi_engine.send_cc(bus_ch, 21 + b_idx, freq_to_midi_raw(msg["freq"]))
        if "q" in msg:
            midi_engine.send_cc(bus_ch, 31 + b_idx, q_to_midi_raw(msg["q"]))

    elif action == "setLimiter":
        bus = msg.get("bus", "main")
        bus_ch = MASTER_BUS_CH_MAP.get(bus, 8)
        lim_db = float(msg.get("value", 0.0))
        raw = int(round(((lim_db + 24.0) / 24.0) * 127.0))
        midi_engine.send_cc(bus_ch, 8, raw)

    elif action == "setBusBalance":
        bus = msg.get("bus", "main")
        bus_ch = MASTER_BUS_CH_MAP.get(bus, 8)
        bal = float(msg.get("value", 0.0))
        raw = int(round(((bal + 10.0) / 20.0) * 127.0))
        midi_engine.send_cc(bus_ch, 10, raw)

    elif action == "setFx":
        fx_num = int(msg.get("fxNum", 1))
        fx_engine_ch = 14 if fx_num == 1 else 15
        fx_bus_ch = 11 if fx_num == 1 else 12
        if "presetIdx" in msg:
            p_idx = int(msg["presetIdx"])
            midi_engine.send_pc(fx_engine_ch, p_idx)
        if "param1" in msg:
            midi_engine.send_cc(fx_engine_ch, 1, int(msg["param1"]))
        if "param2Idx" in msg:
            midi_engine.send_cc(fx_engine_ch, 2, 127 if int(msg["param2Idx"]) else 0)
        if "mute" in msg:
            midi_engine.send_cc(fx_bus_ch, 5, 127 if msg["mute"] else 0)
        if "levelMain" in msg:
            midi_engine.send_cc(fx_bus_ch, 7, int(msg["levelMain"]))

def midi_watchdog_loop():
    while True:
        try:
            midi_engine.scan_and_connect()
        except Exception:
            pass
        time.sleep(3.0)

# -----------------------------------------------------------------------------
# NETWORK UTILS
# -----------------------------------------------------------------------------
def get_all_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        lan_ip = s.getsockname()[0]
        s.close()
        if not lan_ip.startswith("127."):
            ips.append(lan_ip)
    except Exception:
        pass
    try:
        hostname = socket.gethostname()
        for ip in socket.gethostbyname_ex(hostname)[2]:
            if not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    return ips


# -----------------------------------------------------------------------------
# BEHRINGER FLOW 8 BLUETOOTH LE (GATT) REAL-TIME HARDWARE FADER ENGINE
# Reverse-engineered from FLOW Mix APK (libcom_musicgroup_xairbt.so) & Firmware v11748
# -----------------------------------------------------------------------------
FLOW8_BLE_KNOWN_ADDR = "E8:12:A3:7E:70:CE"
FLOW8_BLE_SERVICE_UUID = "14839ad4-8d7e-415c-9a42-167340cf2339"
FLOW8_BLE_CHAR_CMD_UUID = "0034594a-a8e7-4b1a-a6b1-cd5243059a57"
FLOW8_BLE_CHAR_ALT1_UUID = "0035594a-a8e7-4b1a-a6b1-cd5243059a57"
FLOW8_BLE_CHAR_ALT2_UUID = "0036594a-a8e7-4b1a-a6b1-cd5243059a57"

# Exact 256-entry float32 dB lookup table from libcom_musicgroup_xairbt.so (0x066f48)
XAIRBT_FADER_DB_TABLE = [
    -144.0, -88.12, -86.24, -84.35, -82.47, -80.59, -78.71, -76.82, -74.94, -73.06, -71.18, -69.29, -67.41, -65.53, -63.65, -61.76,
    -59.96, -59.33, -58.71, -58.08, -57.45, -56.82, -56.2, -55.57, -54.94, -54.31, -53.69, -53.06, -52.43, -51.8, -51.18, -50.55,
    -49.92, -49.29, -48.67, -48.04, -47.41, -46.78, -46.16, -45.53, -44.9, -44.27, -43.65, -43.02, -42.39, -41.76, -41.14, -40.51,
    -39.88, -39.25, -38.63, -38.0, -37.37, -36.75, -36.12, -35.49, -34.86, -34.24, -33.61, -32.98, -32.35, -31.73, -31.1, -30.47,
    -29.92, -29.61, -29.29, -28.98, -28.67, -28.35, -28.04, -27.73, -27.41, -27.1, -26.78, -26.47, -26.16, -25.84, -25.53, -25.22,
    -24.9, -24.59, -24.27, -23.96, -23.65, -23.33, -23.02, -22.71, -22.39, -22.08, -21.76, -21.45, -21.14, -20.82, -20.51, -20.2,
    -19.88, -19.57, -19.25, -18.94, -18.63, -18.31, -18.0, -17.69, -17.37, -17.06, -16.75, -16.43, -16.12, -15.8, -15.49, -15.18,
    -14.86, -14.55, -14.24, -13.92, -13.61, -13.29, -12.98, -12.67, -12.35, -12.04, -11.73, -11.41, -11.1, -10.78, -10.47, -10.16,
    -9.92, -9.76, -9.61, -9.45, -9.29, -9.14, -8.98, -8.82, -8.67, -8.51, -8.35, -8.2, -8.04, -7.88, -7.73, -7.57,
    -7.41, -7.25, -7.1, -6.94, -6.78, -6.63, -6.47, -6.31, -6.16, -6.0, -5.84, -5.69, -5.53, -5.37, -5.22, -5.06,
    -4.9, -4.75, -4.59, -4.43, -4.27, -4.12, -3.96, -3.8, -3.65, -3.49, -3.33, -3.18, -3.02, -2.86, -2.71, -2.55,
    -2.39, -2.24, -2.08, -1.92, -1.76, -1.61, -1.45, -1.29, -1.14, -0.98, -0.82, -0.67, -0.51, -0.35, -0.2, 0.0,
    0.12, 0.27, 0.43, 0.59, 0.75, 0.9, 1.06, 1.22, 1.37, 1.53, 1.69, 1.84, 2.0, 2.16, 2.31, 2.47,
    2.63, 2.78, 2.94, 3.1, 3.25, 3.41, 3.57, 3.73, 3.88, 4.04, 4.2, 4.35, 4.51, 4.67, 4.82, 4.98,
    5.14, 5.29, 5.45, 5.61, 5.76, 5.92, 6.08, 6.24, 6.39, 6.55, 6.71, 6.86, 7.02, 7.18, 7.33, 7.49,
    7.65, 7.8, 7.96, 8.12, 8.27, 8.43, 8.59, 8.75, 8.9, 9.06, 9.22, 9.37, 9.53, 9.69, 9.84, 10.0
]


def fix8_to_ui_fader(fix8_val):
    """Convert 0..255 BLE fix8 fader level to 0..127 UI fader value and exact dB."""
    idx = max(0, min(255, int(fix8_val)))
    if idx == 0:
        return 0, -144.0
    db_val = XAIRBT_FADER_DB_TABLE[idx]
    if db_val <= -70.0:
        # Keep slight movement above bottom visible (1..2)
        ui_val = 1 if idx < 6 else 2
    else:
        ui_val = max(1, min(127, int(round(((db_val + 70.0) / 80.0) * 127.0))))
    return ui_val, db_val


def make_xairbt_packet(cmd_type, payload=b""):
    """Build single-chunk xairbt BLE wire packet: [cmd, 0x01, ...payload..., checksum]."""
    body = bytes([cmd_type & 0xFF, 0x01]) + bytes(payload)
    chk = sum(body) & 0xFF
    return body + bytes([chk])


class Flow8BleEngine:
    def __init__(self):
        self.connected = False
        self.state = "disconnected"  # disconnected | scanning | connecting | handshaking | connected | error
        self.status_text = "พร้อมเชื่อมต่อ (กดปุ่ม PAIR APP บนมิกเซอร์แล้วคลิก Connect)"
        self.device_address = FLOW8_BLE_KNOWN_ADDR
        self.device_name = "FLOW 8 LE"
        self.firmware_build = 11748
        self.packets_received = 0
        self.client_id = b"FLOW8REMOTEPRO01"  # 16-byte persistent client ID
        self._manual_connect_until = 0.0
        self._disconnect_requested = False
        self._dump_requested = False
        self._wake_event = threading.Event()
        self._thread = None
        self._multi_chunks = {}  # msg_seq_id -> {cmd, total, chunks: {idx: bytes}}

    def request_midi_dump(self):
        self._dump_requested = True

    def _set_status(self, state, text, connected=None):
        self.state = state
        self.status_text = text
        if connected is not None:
            self.connected = connected
        broadcast_sse({
            "action": "bleStatus",
            "bleConnected": self.connected,
            "bleState": self.state,
            "bleStatusText": self.status_text,
            "bleAddress": self.device_address,
            "bleName": self.device_name,
            "blePackets": self.packets_received,
            "bleFirmware": self.firmware_build,
            "clientId": "server_ble",
            "isLocalhost": True
        })

    def request_connect(self, duration_sec=180.0):
        """User clicked Connect BLE in UI: trigger intensive 180s scan + pairing window."""
        self._disconnect_requested = False
        self._manual_connect_until = time.time() + duration_sec
        self._wake_event.set()
        if not self.connected:
            self._set_status("scanning", "กำลังดักฟังสัญญาณ FLOW 8 LE... (กรุณากดปุ่ม PAIR APP บนมิกเซอร์ได้เลย)", connected=False)

    def request_disconnect(self):
        self._disconnect_requested = True
        self._manual_connect_until = 0.0
        self._wake_event.set()

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._thread_main, daemon=True)
        self._thread.start()

    def _thread_main(self):
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self._async_loop())

    def _handle_decoded_cmd(self, cmd, payload, send_queue):
        """Process decoded xairbt command from FLOW 8 hardware."""
        BUS_ID_MAP = {0x0F: "main", 0x0A: "mon1", 0x0B: "mon2", 0x0C: "fx1", 0x0D: "fx2"}

        # 0x35: HandshakeHost (21-byte payload: 16B id, 1B pairing_any, 2B proto_ver, 2B fw_build)
        if cmd == 0x35 and len(payload) >= 17:
            host_id = payload[0:16]
            pairing_any = payload[16]
            if len(payload) >= 21:
                self.firmware_build = int.from_bytes(payload[19:21], "little")
            # Choose ID to send in 0x39 HandshakeClient:
            # - If pairing_any == 1 (60S PAIRING APP active on mixer), send our 16-byte client_id so mixer saves us!
            # - If pairing_any == 0 and host_id is non-zero, echo host_id (or our client_id) so we match without needing PAIR APP!
            if pairing_any == 1:
                reply_id = self.client_id
            elif any(b != 0 for b in host_id):
                reply_id = host_id
            else:
                reply_id = self.client_id

            pkt39 = make_xairbt_packet(0x39, reply_id)
            send_queue.append(pkt39)
            self._set_status("handshaking", f"พบ FLOW 8 LE (FW v{self.firmware_build}) กำลังยืนยัน Handshake...", connected=False)
            return

        # 0x36: HandshakeReply -> Handshake succeeded! Request full mixer state (0x37)
        if cmd == 0x36:
            self._set_status("connected", f"เชื่อมต่อ FLOW 8 LE สำเร็จ! (เลื่อนก้าน Fader บนมิกเซอร์ได้เลย)", connected=True)
            send_queue.append(make_xairbt_packet(0x37, b""))
            # Also trigger USB MIDI hardware dump if USB cable is connected
            if midi_engine.connected:
                midi_engine.request_hardware_dump()
            return

        # 0x06: ChannelMaster (Physical Fader moved! 3-byte payload: [id, dst, fix8_db])
        if cmd == 0x06 and len(payload) >= 3:
            ch_id = payload[0]
            dst_id = payload[1]
            fix8_db = payload[2]
            ui_val, db_val = fix8_to_ui_fader(fix8_db)
            dst_bus = BUS_ID_MAP.get(dst_id, "main")

            if not self.connected:
                self._set_status("connected", "เชื่อมต่อ FLOW 8 LE สำเร็จ! (ซิงค์ก้าน Fader แบบเรียลไทม์)", connected=True)

            if 0 <= ch_id <= 6:
                with session_lock:
                    live_session["channels"][ch_id]["busSends"][dst_bus] = ui_val
                broadcast_sse({
                    "action": "setFader",
                    "channel": ch_id,
                    "bus": dst_bus,
                    "value": ui_val,
                    "db": round(db_val, 2),
                    "clientId": "hardware_ble",
                    "isLocalhost": True,
                    "source": "hardware"
                })
            elif ch_id in BUS_ID_MAP:
                master_bus = BUS_ID_MAP[ch_id]
                with session_lock:
                    if master_bus in live_session["masterBuses"]:
                        live_session["masterBuses"][master_bus]["level"] = ui_val
                broadcast_sse({
                    "action": "setMasterFader",
                    "bus": master_bus,
                    "value": ui_val,
                    "db": round(db_val, 2),
                    "clientId": "hardware_ble",
                    "isLocalhost": True,
                    "source": "hardware"
                })
            return

        # 0x08: ChannelMute ([id, mute_bool])
        if cmd == 0x08 and len(payload) >= 2:
            ch_id = payload[0]
            muted = bool(payload[1])
            if 0 <= ch_id <= 6:
                with session_lock:
                    live_session["channels"][ch_id]["mute"] = muted
                broadcast_sse({
                    "action": "setMute",
                    "channel": ch_id,
                    "value": muted,
                    "clientId": "hardware_ble",
                    "isLocalhost": True,
                    "source": "hardware"
                })
            elif ch_id in BUS_ID_MAP:
                master_bus = BUS_ID_MAP[ch_id]
                with session_lock:
                    if master_bus in live_session["masterBuses"]:
                        live_session["masterBuses"][master_bus]["mute"] = muted
                broadcast_sse({
                    "action": "setMasterMute",
                    "bus": master_bus,
                    "value": muted,
                    "clientId": "hardware_ble",
                    "isLocalhost": True,
                    "source": "hardware"
                })
            return

        # 0x01: ChannelSolo ([id, solo_bool])
        if cmd == 0x01 and len(payload) >= 2:
            ch_id = payload[0]
            solo = bool(payload[1])
            if 0 <= ch_id <= 6:
                with session_lock:
                    live_session["channels"][ch_id]["solo"] = solo
                broadcast_sse({
                    "action": "setSolo",
                    "channel": ch_id,
                    "value": solo,
                    "clientId": "hardware_ble",
                    "isLocalhost": True,
                    "source": "hardware"
                })
            return

        # 0x00: ChannelPan ([id, fix8_pan])
        if cmd == 0x00 and len(payload) >= 2:
            ch_id = payload[0]
            fix8_pan = payload[1]
            if 0 <= ch_id <= 6:
                pan_val = max(0, min(127, int(round((fix8_pan / 255.0) * 127.0))))
                with session_lock:
                    live_session["channels"][ch_id]["pan"] = pan_val
                broadcast_sse({
                    "action": "setPan",
                    "channel": ch_id,
                    "value": pan_val,
                    "clientId": "hardware_ble",
                    "isLocalhost": True,
                    "source": "hardware"
                })
            return

        # 0x02: ChannelGain ([id, fix8_gain])
        if cmd == 0x02 and len(payload) >= 2:
            ch_id = payload[0]
            fix8_gain = payload[1]
            if 0 <= ch_id <= 6:
                gain_db = round(-20.0 + (fix8_gain / 255.0) * 80.0, 1)
                with session_lock:
                    live_session["channels"][ch_id]["gain"] = gain_db
                broadcast_sse({
                    "action": "setGain",
                    "channel": ch_id,
                    "value": gain_db,
                    "clientId": "hardware_ble",
                    "isLocalhost": True,
                    "source": "hardware"
                })
            return

        # 0x41: OutputChannelSelect (Hardware bus layer button pressed on mixer!)
        if cmd == 0x41 and len(payload) >= 1:
            bus_id = payload[0]
            if bus_id in BUS_ID_MAP:
                bus_key = BUS_ID_MAP[bus_id]
                with session_lock:
                    live_session["currentBus"] = bus_key
                broadcast_sse({
                    "action": "switchBus",
                    "bus": bus_key,
                    "clientId": "hardware_ble",
                    "isLocalhost": True,
                    "source": "hardware"
                })
            return

    def _on_raw_ble_packet(self, data, send_queue):
        """Parse single-chunk or multi-chunk xairbt BLE wire packet."""
        pkt = bytes(data)
        if len(pkt) < 3:
            return
        self.packets_received += 1
        cmd = pkt[0]
        num_chunks = pkt[1]

        if num_chunks == 1:
            payload = pkt[2:-1]
            self._handle_decoded_cmd(cmd, payload, send_queue)
        elif num_chunks > 1 and len(pkt) >= 5:
            seq_id = pkt[2]
            chunk_idx = pkt[3]
            chunk_payload = pkt[4:-1]
            entry = self._multi_chunks.get(seq_id)
            if not entry or entry["cmd"] != cmd or entry["total"] != num_chunks:
                entry = {"cmd": cmd, "total": num_chunks, "chunks": {}}
                self._multi_chunks[seq_id] = entry
            entry["chunks"][chunk_idx] = chunk_payload
            if len(entry["chunks"]) == num_chunks:
                full_payload = b"".join(entry["chunks"][i] for i in range(num_chunks) if i in entry["chunks"])
                del self._multi_chunks[seq_id]
                self._handle_decoded_cmd(cmd, full_payload, send_queue)

    async def _async_loop(self):
        import asyncio
        import uuid
        try:
            from winrt.windows.devices.bluetooth import (
                BluetoothLEDevice,
                BluetoothCacheMode,
                BluetoothAddressType,
            )
            from winrt.windows.devices.bluetooth.advertisement import (
                BluetoothLEAdvertisementWatcher,
            )
            from winrt.windows.devices.bluetooth.genericattributeprofile import (
                GattSession,
                GattCommunicationStatus,
                GattClientCharacteristicConfigurationDescriptorValue,
                GattWriteOption,
            )
            from winrt.windows.storage.streams import DataReader, DataWriter
        except Exception as e:
            self._set_status("error", f"ไม่พบโมดูล Windows WinRT Bluetooth ({e})", connected=False)
            return

        svc_uuid = uuid.UUID(FLOW8_BLE_SERVICE_UUID)
        cmd_char_uuid = uuid.UUID(FLOW8_BLE_CHAR_CMD_UUID)
        loop = asyncio.get_running_loop()

        while True:
            try:
                now = time.time()
                is_manual = now < self._manual_connect_until
                if self._disconnect_requested:
                    self._set_status("disconnected", "ตัดการเชื่อมต่อ BLE แล้ว (คลิก Connect เพื่อเชื่อมต่อใหม่)", connected=False)
                    self._wake_event.clear()
                    await asyncio.sleep(1.0)
                    continue

                self._wake_event.clear()

                # Listen for FLOW 8 LE advertisements and inspect Section 0x20 (isInPairingProcess byte)
                adv_info = {"addr_int": None, "rssi": -60, "is_pairing": False}
                adv_event = asyncio.Event()

                def _on_adv(_sender, args):
                    try:
                        addr_int = args.bluetooth_address
                        is_flow = (addr_int == 0xE812A37E70CE)
                        if not is_flow:
                            for u in args.advertisement.service_uuids:
                                if str(u).lower() == FLOW8_BLE_SERVICE_UUID:
                                    is_flow = True
                                    break
                        if not is_flow:
                            return

                        is_pairing = False
                        for ds in args.advertisement.data_sections:
                            if ds.data_type == 0x20 and ds.data.length >= 5:
                                r = DataReader.from_buffer(ds.data)
                                raw_b = bytes([r.read_byte() for _ in range(ds.data.length)])
                                # d4 9a 83 14 [isInPairingProcess] ...
                                if raw_b[:4] == b"\xd4\x9a\x83\x14":
                                    is_pairing = (raw_b[4] == 1)
                        adv_info["addr_int"] = addr_int
                        adv_info["rssi"] = args.raw_signal_strength_in_dbm
                        adv_info["is_pairing"] = is_pairing
                        loop.call_soon_threadsafe(adv_event.set)
                    except Exception:
                        pass

                watcher = BluetoothLEAdvertisementWatcher()
                tok = watcher.add_received(_on_adv)
                watcher.start()
                try:
                    await asyncio.wait_for(adv_event.wait(), timeout=2.5)
                except asyncio.TimeoutError:
                    pass
                finally:
                    try:
                        watcher.remove_received(tok)
                        watcher.stop()
                    except Exception:
                        pass

                if adv_info["addr_int"] is None:
                    if time.time() < self._manual_connect_until:
                        rem = max(1, int(self._manual_connect_until - time.time()))
                        self._set_status(
                            "scanning",
                            f"กำลังค้นหาคลื่น FLOW 8 LE... ({rem}s) กรุณาปิดแอปมือถือแล้วกด PAIR APP บนมิกเซอร์",
                            connected=False,
                        )
                        await asyncio.sleep(0.3)
                    else:
                        await asyncio.sleep(1.5)
                    continue

                addr_int = adv_info["addr_int"]
                rssi = adv_info["rssi"]
                is_pairing = adv_info["is_pairing"]
                mac_str = ":".join(f"{(addr_int >> (8 * i)) & 0xFF:02X}" for i in range(5, -1, -1))
                self.device_address = mac_str

                # If user pressed PAIR APP on mixer, automatically extend manual connect window!
                if is_pairing:
                    self._manual_connect_until = max(self._manual_connect_until, time.time() + 65.0)
                    is_manual = True
                    self._set_status(
                        "connecting",
                        f"🔥 ตรวจพบโหมด PAIR APP จาก {self.device_name} ({rssi} dBm)! กำลังเชื่อมต่อ GATT...",
                        connected=False,
                    )
                elif is_manual:
                    self._set_status(
                        "connecting",
                        f"📡 พบคลื่น {self.device_name} ({rssi} dBm) — กำลังเชื่อมต่อ GATT...",
                        connected=False,
                    )

                # Connect via WinRT with RANDOM address type (required for E8:12:A3:7E:70:CE)
                dev = await BluetoothLEDevice.from_bluetooth_address_with_bluetooth_address_type_async(
                    addr_int, BluetoothAddressType.RANDOM
                )
                if dev is None:
                    await asyncio.sleep(0.4)
                    continue

                session = await GattSession.from_device_id_async(dev.bluetooth_device_id)
                session.maintain_connection = True

                # Query ONLY the FLOW 8 service (2 GATT requests total instead of 25+)
                max_tries = 6 if is_pairing else 2
                target_service = None
                for attempt in range(max_tries):
                    svc_res = await dev.get_gatt_services_for_uuid_async(svc_uuid, BluetoothCacheMode.UNCACHED)
                    if svc_res.status == GattCommunicationStatus.SUCCESS and svc_res.services and len(svc_res.services) > 0:
                        target_service = svc_res.services[0]
                        break
                    await asyncio.sleep(0.35)

                if target_service is None:
                    try:
                        session.maintain_connection = False
                        session.close()
                        dev.close()
                    except Exception:
                        pass
                    if not is_pairing:
                        rem = max(1, int(self._manual_connect_until - time.time()))
                        if is_manual:
                            self._set_status(
                                "scanning",
                                f"📡 รับสัญญาณ {self.device_name} ได้ชัดเจน ({rssi} dBm) — กำลังเชื่อมต่อซ้ำ... ({rem}s)",
                                connected=False,
                            )
                        await asyncio.sleep(0.6)
                    continue

                self._set_status(
                    "handshaking",
                    f"เปิดท่อ GATT สำเร็จ! กำลังส่งรหัสจับคู่ Handshake กับ {self.device_name}...",
                    connected=False,
                )

                char_res = await target_service.get_characteristics_for_uuid_async(
                    cmd_char_uuid, BluetoothCacheMode.UNCACHED
                )
                if char_res.status != GattCommunicationStatus.SUCCESS or not char_res.characteristics:
                    try:
                        target_service.close()
                        session.close()
                        dev.close()
                    except Exception:
                        pass
                    continue

                cmd_char = char_res.characteristics[0]
                send_queue = []
                pkts_at_start = self.packets_received

                def _ble_log(msg_str):
                    try:
                        log_path = os.path.join(APP_DIR, "ble_debug.log")
                        with open(log_path, "a", encoding="utf-8") as lf:
                            lf.write(f"[{time.strftime('%H:%M:%S')}] {msg_str}\n")
                    except Exception:
                        pass

                _ble_log(f"GATT char opened: props={cmd_char.characteristic_properties} conn_status={dev.connection_status} is_pairing={is_pairing}")

                def _on_char_value_changed(_sender, args):
                    try:
                        buf = args.characteristic_value
                        r = DataReader.from_buffer(buf)
                        raw_pkt = bytes([r.read_byte() for _ in range(buf.length)])
                        _ble_log(f"RX ({len(raw_pkt)}B): {raw_pkt.hex()}")
                        loop.call_soon_threadsafe(self._on_raw_ble_packet, raw_pkt, send_queue)
                    except Exception as ex:
                        _ble_log(f"RX err: {ex}")

                # 1. Register local value_changed handler (matches APK CommandCharacteristic.registerForNotifications)
                val_token = cmd_char.add_value_changed(_on_char_value_changed)

                # 2. Also attempt CCCD Notify write (non-fatal if characteristic has no CCCD descriptor)
                try:
                    cccd_status = await cmd_char.write_client_characteristic_configuration_descriptor_async(
                        GattClientCharacteristicConfigurationDescriptorValue.NOTIFY
                    )
                    _ble_log(f"CCCD write status: {cccd_status}")
                except Exception as ex:
                    _ble_log(f"CCCD write skipped: {ex}")

                # Active GATT communication + Real-time Hardware Snapshot Polling loop (0x4B -> USB MIDI SysEx)
                fallback_sent = False
                state_req_sent = False
                write_ok_count = 0
                conn_start_t = time.time()
                last_poll_t = 0.0
                pkt_4b = make_xairbt_packet(0x4B, b"")

                while not self._disconnect_requested:
                    now_t = time.time()
                    elapsed = now_t - conn_start_t
                    # Allow up to 4.5s at start for connection_status to settle to 1 (CONNECTED)
                    if elapsed > 4.5 and dev.connection_status != 1:
                        _ble_log(f"Loop exit: dev.connection_status={dev.connection_status} after {elapsed:.1f}s")
                        break

                    # Send 0x39 HandshakeClient after 0.15s to authenticate against bt_last_paired
                    if not fallback_sent and elapsed > 0.15:
                        fallback_sent = True
                        if not send_queue:
                            _ble_log("Queueing 0x39 HandshakeClient")
                            send_queue.append(make_xairbt_packet(0x39, self.client_id))

                    # Queue initial 0x37 + 0x4B at 0.45s
                    if fallback_sent and not state_req_sent and elapsed > 0.45:
                        state_req_sent = True
                        send_queue.append(make_xairbt_packet(0x37, b""))
                        send_queue.append(pkt_4b)
                        last_poll_t = now_t

                    # Continuous real-time 0x4B hardware dump poll every 0.18s (~5.5 Hz) while connected
                    if state_req_sent and dev.connection_status == 1 and not send_queue:
                        if self._dump_requested or (now_t - last_poll_t) >= 0.18:
                            self._dump_requested = False
                            last_poll_t = now_t
                            send_queue.append(pkt_4b)

                    while send_queue:
                        pkt = send_queue.pop(0)
                        try:
                            w = DataWriter()
                            w.write_bytes(bytes(pkt))
                            buf = w.detach_buffer()
                            res_w = await cmd_char.write_value_with_result_async(
                                buf, GattWriteOption.WRITE_WITH_RESPONSE
                            )
                            if res_w.status != GattCommunicationStatus.SUCCESS:
                                res_w = await cmd_char.write_value_with_result_async(
                                    buf, GattWriteOption.WRITE_WITHOUT_RESPONSE
                                )
                            if pkt[0] != 0x4B or res_w.status != GattCommunicationStatus.SUCCESS:
                                _ble_log(f"TX ({len(pkt)}B) cmd=0x{pkt[0]:02x}: {bytes(pkt).hex()} -> status={res_w.status} conn={dev.connection_status}")
                            if res_w.status == GattCommunicationStatus.SUCCESS:
                                write_ok_count += 1
                                if not self.connected and dev.connection_status == 1:
                                    self._set_status(
                                        "connected",
                                        f"เชื่อมต่อ {self.device_name} สำเร็จ! เลื่อนก้าน Fader บนมิกเซอร์ได้เลย",
                                        connected=True,
                                    )
                                    midi_engine._force_full_sync = True
                        except Exception as ex:
                            _ble_log(f"TX err: {ex}")
                        if send_queue:
                            await asyncio.sleep(0.06)

                    if write_ok_count == 0 and self.packets_received == pkts_at_start and elapsed > 4.0:
                        _ble_log("No TX/RX succeeded within 4.0s, retrying connection")
                        break

                    await asyncio.sleep(0.02)

                try:
                    cmd_char.remove_value_changed(val_token)
                    target_service.close()
                    session.maintain_connection = False
                    session.close()
                    dev.close()
                except Exception:
                    pass

                self.connected = False
                if self._disconnect_requested:
                    self._set_status("disconnected", "ตัดการเชื่อมต่อ BLE แล้ว", connected=False)
                else:
                    self._set_status(
                        "disconnected",
                        "สัญญาณ BLE หลุด — กด PAIR APP บนมิกเซอร์แล้วคลิก Connect เพื่อเชื่อมต่อใหม่",
                        connected=False,
                    )

            except Exception:
                await asyncio.sleep(0.8)


ble_engine = Flow8BleEngine()

# -----------------------------------------------------------------------------
# HTTP REQUEST HANDLER
# -----------------------------------------------------------------------------
class Flow8Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Prefer APP_DIR if index.html exists there, else BUNDLE_DIR
        serve_dir = APP_DIR if os.path.exists(os.path.join(APP_DIR, "index.html")) else BUNDLE_DIR
        super().__init__(*args, directory=serve_dir, **kwargs)

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        # 0. API: Hardware & Network Status
        if self.path == "/api/status" or self.path.startswith("/api/status?"):
            ips = get_all_ips()
            primary_ip = ips[0] if ips else "127.0.0.1"
            status_obj = {
                "status": "ok",
                "midiConnected": midi_engine.connected,
                "midiOutName": midi_engine.out_name,
                "midiInName": midi_engine.in_name,
                "bleConnected": ble_engine.connected,
                "bleState": ble_engine.state,
                "bleStatusText": ble_engine.status_text,
                "bleAddress": ble_engine.device_address,
                "bleName": ble_engine.device_name,
                "blePackets": ble_engine.packets_received,
                "bleFirmware": ble_engine.firmware_build,
                "lanIps": ips,
                "lanUrl": f"http://{primary_ip}:{PORT}"
            }
            data = json.dumps(status_obj).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        # 1. API: Get Live Session State (Used by clients on initial load and refresh)
        if self.path == "/api/session" or self.path.startswith("/api/session?"):
            with session_lock:
                data = json.dumps(live_session).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        # 2. API: Server-Sent Events (Real-time Full Duplex push to all screens)
        if self.path.startswith("/api/events"):
            client_id = None
            if "clientId=" in self.path:
                client_id = self.path.split("clientId=")[1].split("&")[0]

            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

            client_q = queue.Queue(maxsize=150)
            with sse_lock:
                sse_subscribers.append((client_q, client_id))

            init_msg = f"data: {json.dumps({'type': 'connected', 'clientId': client_id})}\n\n".encode("utf-8")
            try:
                self.wfile.write(init_msg)
                self.wfile.flush()
            except Exception:
                with sse_lock:
                    if (client_q, client_id) in sse_subscribers:
                        sse_subscribers.remove((client_q, client_id))
                return

            last_ping = time.time()
            try:
                while True:
                    try:
                        msg = client_q.get(timeout=1.0)
                        self.wfile.write(msg)
                        self.wfile.flush()
                    except queue.Empty:
                        pass

                    now = time.time()
                    if now - last_ping > 15.0:
                        self.wfile.write(b": ping\n\n")
                        self.wfile.flush()
                        last_ping = now
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass
            finally:
                with sse_lock:
                    if (client_q, client_id) in sse_subscribers:
                        sse_subscribers.remove((client_q, client_id))
            return

        super().do_GET()

    def do_POST(self):
        if self.path == "/api/ble/connect":
            ble_engine.request_connect(duration_sec=120.0)
            resp = json.dumps({
                "status": "ok",
                "bleState": ble_engine.state,
                "bleStatusText": ble_engine.status_text,
                "bleConnected": ble_engine.connected
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        if self.path == "/api/ble/disconnect":
            ble_engine.request_disconnect()
            resp = json.dumps({"status": "ok"}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        if self.path == "/api/midi/dump":
            if midi_engine.connected:
                midi_engine.request_hardware_dump()
                msg_txt = "สั่งดึงค่า Fader และ EQ จากสาย USB MIDI (MIDI-DUMP) สำเร็จ!"
            else:
                msg_txt = "ไม่ได้เชื่อมต่อสาย USB MIDI"
            resp = json.dumps({
                "status": "ok",
                "midiConnected": midi_engine.connected,
                "message": msg_txt
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        if self.path == "/api/action":
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len)
            try:
                msg = json.loads(body.decode("utf-8"))
            except Exception as e:
                self.send_error(400, f"Invalid JSON: {e}")
                return

            action = msg.get("action")
            client_id = msg.get("clientId")
            with session_lock:
                if action == "setFader":
                    ch = msg.get("channel", 0)
                    bus = msg.get("bus", "main")
                    val = msg.get("value", 100)
                    if 0 <= ch < len(live_session["channels"]):
                        live_session["channels"][ch]["busSends"][bus] = val

                elif action == "setMasterFader":
                    bus = msg.get("bus", "main")
                    val = msg.get("value", 100)
                    if bus in live_session["masterBuses"]:
                        live_session["masterBuses"][bus]["level"] = val

                elif action == "setPan":
                    ch = msg.get("channel", 0)
                    val = msg.get("value", 64)
                    if 0 <= ch < len(live_session["channels"]):
                        live_session["channels"][ch]["pan"] = val

                elif action == "setMute":
                    ch = msg.get("channel", 0)
                    val = bool(msg.get("value", False))
                    if 0 <= ch < len(live_session["channels"]):
                        live_session["channels"][ch]["mute"] = val

                elif action == "setMasterMute":
                    bus = msg.get("bus", "main")
                    val = bool(msg.get("value", False))
                    if bus in live_session["masterBuses"]:
                        live_session["masterBuses"][bus]["mute"] = val

                elif action == "setSolo":
                    ch = msg.get("channel", 0)
                    val = bool(msg.get("value", False))
                    if 0 <= ch < len(live_session["channels"]):
                        live_session["channels"][ch]["solo"] = val

                elif action == "setGain":
                    ch = msg.get("channel", 0)
                    val = float(msg.get("value", 0.0))
                    if 0 <= ch < len(live_session["channels"]):
                        live_session["channels"][ch]["gain"] = val

                elif action == "setComp":
                    ch = msg.get("channel", 0)
                    val = float(msg.get("value", 0.0))
                    if 0 <= ch < len(live_session["channels"]):
                        live_session["channels"][ch]["comp"] = val

                elif action == "setHPF":
                    ch = msg.get("channel", 0)
                    val = bool(msg.get("value", False))
                    cut = float(msg.get("lowcut", 80.0))
                    if 0 <= ch < len(live_session["channels"]):
                        live_session["channels"][ch]["hpfOn"] = val
                        live_session["channels"][ch]["lowcut"] = cut

                elif action == "set48V":
                    ch = msg.get("channel", 0)
                    val = bool(msg.get("value", False))
                    if 0 <= ch < len(live_session["channels"]):
                        live_session["channels"][ch]["phantom"] = val

                elif action == "setDelay":
                    bus = msg.get("bus", "main")
                    val = float(msg.get("value", 0.0))
                    if bus in live_session["masterBuses"]:
                        live_session["masterBuses"][bus]["delay"] = val

                elif action == "setLimiter":
                    bus = msg.get("bus", "main")
                    val = float(msg.get("value", 0.0))
                    if bus in live_session["masterBuses"]:
                        live_session["masterBuses"][bus]["limiterdB"] = val

                elif action == "setBusBalance":
                    bus = msg.get("bus", "main")
                    val = float(msg.get("value", 0.0))
                    if bus in live_session["masterBuses"]:
                        live_session["masterBuses"][bus]["pandB"] = val

                elif action == "setEqBand":
                    ch = msg.get("channel", 0)
                    bIdx = msg.get("bandIndex", 0)
                    if 0 <= ch < len(live_session["channels"]) and 0 <= bIdx < 4:
                        c_obj = live_session["channels"][ch]
                        if "gain" in msg:
                            c_obj["peqGain"][bIdx] = float(msg["gain"])
                        if "freq" in msg:
                            c_obj["peqFreq"][bIdx] = float(msg["freq"])
                        if "q" in msg:
                            c_obj["peqQ"][bIdx] = float(msg["q"])
                        if "peqType" in msg:
                            c_obj["peqType"][bIdx] = str(msg["peqType"])
                        if "bypass" in msg:
                            c_obj["peqBypass"][bIdx] = bool(msg["bypass"])

                elif action == "setGeqBand":
                    bus = msg.get("bus", "main")
                    bIdx = msg.get("bandIndex", 0)
                    if bus in live_session["masterBuses"] and 0 <= bIdx < 9:
                        m_obj = live_session["masterBuses"][bus]
                        if "gain" in msg and "geqGain" in m_obj:
                            m_obj["geqGain"][bIdx] = float(msg["gain"])
                        if "freq" in msg and "geqFreq" in m_obj:
                            m_obj["geqFreq"][bIdx] = float(msg["freq"])
                        if "q" in msg and "geqQ" in m_obj:
                            m_obj["geqQ"][bIdx] = float(msg["q"])

                elif action == "setFx":
                    fx_num = msg.get("fxNum", 1)
                    key = f"fx{fx_num}"
                    if "fxState" not in live_session:
                        live_session["fxState"] = {}
                    if key not in live_session["fxState"]:
                        live_session["fxState"][key] = {}
                    for prop in ["presetIdx", "param1", "param2Idx", "pan", "levelMain", "levelMon1", "levelMon2", "tempoMs", "bpm", "mute"]:
                        if prop in msg:
                            live_session["fxState"][key][prop] = msg[prop]

                elif action == "resetAll":
                    reset_type = msg.get("type", "factory")
                    if reset_type == "factory":
                        new_s = create_default_session()
                        live_session.clear()
                        live_session.update(new_s)
                    elif reset_type == "faders":
                        for c in live_session["channels"]:
                            for b in c["busSends"]:
                                c["busSends"][b] = 100
                        for b in live_session["masterBuses"]:
                            live_session["masterBuses"][b]["level"] = 100
                    elif reset_type == "eqs":
                        for c in live_session["channels"]:
                            c["peqGain"] = [0.0, 0.0, 0.0, 0.0]
                        for b in live_session["masterBuses"]:
                            if "geqGain" in live_session["masterBuses"][b]:
                                live_session["masterBuses"][b]["geqGain"] = [0.0]*9

            # Send directly to hardware USB MIDI if not originated from hardware
            if msg.get("source") != "hardware":
                midi_engine._last_ui_action_time = time.time()
                apply_action_to_hardware_midi(msg)

            save_session()
            broadcast_sse(msg, exclude_clientId=client_id)

            resp = json.dumps({"status": "ok"}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        super().do_POST()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

# -----------------------------------------------------------------------------
# SERVER RUNNER FUNCTION
# -----------------------------------------------------------------------------
def start_flow8_server(blocking=True):
    midi_engine.scan_and_connect()
    watchdog = threading.Thread(target=midi_watchdog_loop, daemon=True)
    watchdog.start()
    ble_engine.start()
    ble_engine.request_connect(duration_sec=180.0)

    http.server.ThreadingHTTPServer.allow_reuse_address = True
    lan_ips = get_all_ips()

    print("==================================================================")
    print("  BEHRINGER FLOW 8 PRO ROUTER & NATIVE MIDI HUB (v11748 Engine)")
    print(f"  * LOCALHOST DESKTOP APP: http://127.0.0.1:{PORT}")
    print("  * LAN ACCESSIBLE (iPad / Tablets / Phones):")
    for ip in lan_ips:
        print(f"     -> http://{ip}:{PORT}")
    if midi_engine.connected:
        print(f"  * HARDWARE USB MIDI    : {midi_engine.out_name} [ACTIVE]")
    else:
        print("  * HARDWARE USB MIDI    : Waiting for FLOW 8 USB connection...")
    print("==================================================================")

    httpd = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Flow8Handler)
    if blocking:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            midi_engine.close()
    else:
        srv_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        srv_thread.start()
        return httpd

if __name__ == "__main__":
    start_flow8_server(blocking=True)
