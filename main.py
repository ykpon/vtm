import argparse
import os
import sys
import tempfile

from audio.player import find_virtual_cable, list_output_devices, play_audio
from tts.engines.vosk_engine import VoskTTSEngine
from tts.engines.silero_engine import SileroTTSEngine
from tts.registry import TTSRegistry


def build_registry() -> TTSRegistry:
    registry = TTSRegistry()
    registry.register(VoskTTSEngine())
    registry.register(SileroTTSEngine())
    return registry


def handle_command(line: str, registry: TTSRegistry, state: dict) -> bool:
    """Handle a /command. Returns True if handled."""
    parts = line.strip().split()
    cmd = parts[0].lower()

    if cmd == "/help":
        print(
            "\nCommands:\n"
            "  /tts list              - list available TTS engines\n"
            "  /tts use <name>        - switch active TTS engine\n"
            "  /tts config            - show current TTS config\n"
            "  /tts config <k> <v>    - set TTS config parameter\n"
            "  /device list           - list output audio devices\n"
            "  /device set <index>    - set output device by index\n"
            "  /device auto           - auto-detect virtual cable\n"
            "  /foreplay <text>       - pre-synthesize intro audio\n"
            "  /foreplay-on           - enable foreplay before each message\n"
            "  /foreplay-off          - disable foreplay\n"
            "  /foreplay-status       - show foreplay state\n"
            "  /quit                  - exit\n"
        )
        return True

    if cmd == "/quit":
        print("Bye!")
        sys.exit(0)

    if cmd == "/tts":
        if len(parts) < 2:
            print("Usage: /tts list | use <name> | config [key] [value]")
            return True
        sub = parts[1].lower()

        if sub == "list":
            engines = registry.list_engines()
            print("\nTTS engines:")
            for e in engines:
                print(f"  {e}")
            print()
            return True

        if sub == "use":
            if len(parts) < 3:
                print("Usage: /tts use <name>")
                return True
            print(registry.set_active(parts[2]))
            return True

        if sub == "config":
            engine = registry.get_active()
            if engine is None:
                print("No active TTS engine.")
                return True

            if len(parts) == 2:
                # Show config
                config = engine.get_config()
                schema = engine.get_config_schema()
                print(f"\nConfig for '{engine.name}':")
                for k, v in config.items():
                    desc = schema[k].get("description", "")
                    print(f"  {k} = {v}  ({desc})")
                print()
                return True

            if len(parts) == 3:
                # Show single param
                key = parts[2]
                val = engine.get_config_value(key)
                if val is not None:
                    print(f"  {key} = {val}")
                else:
                    print(f"Unknown parameter '{key}'")
                return True

            # Set param
            key = parts[2]
            value = parts[3]
            print(engine.set_config(key, value))
            return True

        print(f"Unknown /tts subcommand: {sub}")
        return True

    if cmd == "/foreplay":
        text = line.strip()[len("/foreplay"):].strip()
        if not text:
            print("Usage: /foreplay <text>")
            return True
        engine = registry.get_active()
        if engine is None:
            print("No TTS engine selected.")
            return True
        try:
            foreplay_path = os.path.join(tempfile.gettempdir(), "vtm_foreplay.wav")
            print("Synthesizing foreplay audio...")
            engine.synthesize(text, foreplay_path)
            state["foreplay_file"] = foreplay_path
            state.setdefault("foreplay_on", True)
            print(f"Foreplay saved. Text: \"{text}\" [foreplay is ON]")
        except Exception as e:
            print(f"Error: {e}")
        return True

    if cmd == "/foreplay-on":
        if not state.get("foreplay_file"):
            print("No foreplay audio prepared. Use /foreplay <text> first.")
        else:
            state["foreplay_on"] = True
            print("Foreplay enabled.")
        return True

    if cmd == "/foreplay-off":
        state["foreplay_on"] = False
        print("Foreplay disabled.")
        return True

    if cmd == "/foreplay-status":
        on = state.get("foreplay_on", False)
        has_file = bool(state.get("foreplay_file"))
        print(f"Foreplay: {'ON' if on else 'OFF'}, file: {'ready' if has_file else 'not prepared'}")
        return True

    if cmd == "/device":
        if len(parts) < 2:
            print("Usage: /device list | set <index> | auto")
            return True
        sub = parts[1].lower()

        if sub == "list":
            devices = list_output_devices()
            print("\nOutput devices:")
            for idx, name in devices:
                marker = " *" if idx == state.get("device") else ""
                print(f"  [{idx}] {name}{marker}")
            print()
            return True

        if sub == "set":
            if len(parts) < 3:
                print("Usage: /device set <index>")
                return True
            try:
                idx = int(parts[2])
                state["device"] = idx
                devices = dict(list_output_devices())
                name = devices.get(idx, "unknown")
                print(f"Output device set to [{idx}] {name}")
            except ValueError:
                print("Device index must be a number.")
            return True

        if sub == "auto":
            idx = find_virtual_cable()
            if idx is not None:
                state["device"] = idx
                devices = dict(list_output_devices())
                print(f"Found virtual cable: [{idx}] {devices.get(idx, '?')}")
            else:
                print("Virtual cable not found. Use /device list to pick manually.")
            return True

        print(f"Unknown /device subcommand: {sub}")
        return True

    print(f"Unknown command: {cmd}. Type /help for help.")
    return True


def process_text(text: str, registry: TTSRegistry, state: dict) -> str | None:
    """Synthesize and play text. Returns error message or None on success."""
    engine = registry.get_active()
    if engine is None:
        return "No TTS engine selected. Use /tts list and /tts use <name>."

    device = state.get("device")
    if device is None:
        return "No output device set. Use /device list and /device set <index>."

    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name

        engine.synthesize(text, tmp_path)
        if state.get("foreplay_on") and state.get("foreplay_file"):
            play_audio(state["foreplay_file"], device)
        play_audio(tmp_path, device)
    except Exception as e:
        return f"Error: {e}"
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    return None


def init_state() -> dict:
    state = {}
    cable_idx = find_virtual_cable()
    if cable_idx is not None:
        state["device"] = cable_idx
        devices = dict(list_output_devices())
        print(f"Auto-detected virtual cable: [{cable_idx}] {devices.get(cable_idx, '?')}")
    else:
        print("Virtual cable not detected. Use /device list and /device set <index>.")
    return state


def run_console(registry: TTSRegistry, state: dict):
    print("VTM - Voice To Mic")
    print("Type text to synthesize, or /help for commands.\n")

    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not text:
            continue

        if text.startswith("/"):
            handle_command(text, registry, state)
            continue

        err = process_text(text, registry, state)
        if err:
            print(err)


def run_web(registry: TTSRegistry, state: dict, port: int, host: str = "127.0.0.1"):
    from web_server import WebInputServer

    server = WebInputServer(port=port, host=host)
    server.start()
    print(f"VTM - Voice To Mic (web mode)")
    print(f"Web interface: http://{host}:{port}")
    print("Console input is also active. Type /help for commands.\n")

    while True:
        # Check web queue (non-blocking)
        web_text = server.get_text(timeout=0.05)
        if web_text:
            if web_text.startswith("/"):
                print(f"[web] {web_text}")
                handle_command(web_text, registry, state)
            else:
                print(f"[web] {web_text}")
                err = process_text(web_text, registry, state)
                if err:
                    print(err)
            continue

        # Check console input (non-blocking via select on unix, polling on windows)
        try:
            import msvcrt
            if msvcrt.kbhit():
                text = input("> ").strip()
                if text:
                    if text.startswith("/"):
                        handle_command(text, registry, state)
                    else:
                        err = process_text(text, registry, state)
                        if err:
                            print(err)
        except ImportError:
            import select
            if select.select([sys.stdin], [], [], 0.05)[0]:
                text = sys.stdin.readline().strip()
                if text:
                    if text.startswith("/"):
                        handle_command(text, registry, state)
                    else:
                        err = process_text(text, registry, state)
                        if err:
                            print(err)


def main():
    parser = argparse.ArgumentParser(description="VTM - Voice To Mic")
    parser.add_argument(
        "--web", type=int, nargs="?", const=5555, default=None, metavar="PORT",
        help="Start web server for remote input (default port: 5555)",
    )
    parser.add_argument(
        "--host", type=str, default="127.0.0.1",
        help="Web server bind address (default: 127.0.0.1, use 0.0.0.0 for all interfaces)",
    )
    args = parser.parse_args()

    registry = build_registry()
    state = init_state()

    if args.web is not None:
        run_web(registry, state, args.web, args.host)
    else:
        run_console(registry, state)


if __name__ == "__main__":
    main()
