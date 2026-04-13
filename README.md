# VTM — Voice To Mic

Console utility that converts text to speech and plays it through a virtual microphone (e.g. VB-Audio Virtual Cable).

## Requirements

- Python 3.10+
- [VB-Audio Virtual Cable](https://vb-audio.com/Cable/) (or any similar virtual audio device)

## Installation

```bash
pip install -r requirements.txt
```

The first time you synthesize text, the TTS model will be downloaded automatically.

## Usage

```bash
python main.py
```

### Web mode (remote input)

Start with `--web` to launch a built-in web server. Open the URL in a browser and type text remotely:

```bash
python main.py --web                        # localhost:5555
python main.py --web 8080                   # localhost:8080
python main.py --web --host 0.0.0.0         # all interfaces, port 5555
python main.py --web --host 192.168.1.100   # specific LAN address
python main.py --web 8080 --host 0.0.0.0   # all interfaces, port 8080
```

By default the server binds to `127.0.0.1` (localhost only). Use `--host 0.0.0.0` to make it accessible from other devices in the local network, or specify the exact LAN IP.

Console input remains active alongside the web interface.

On startup VTM tries to auto-detect VB-Audio Virtual Cable. If it is not found, select the output device manually:

```
/device list          # show available audio devices
/device set 5         # select device by index
```

After that, simply type text and press Enter — it will be synthesized and played into the selected device:

```
> Hello world
```

### Commands

| Command | Description |
|---|---|
| `/help` | Show all available commands |
| `/tts list` | List available TTS engines |
| `/tts use <name>` | Switch active TTS engine |
| `/tts config` | Show current engine config |
| `/tts config <key> <value>` | Set engine parameter |
| `/device list` | List output audio devices |
| `/device set <index>` | Set output device by index |
| `/device auto` | Auto-detect virtual cable |
| `/foreplay <text>` | Pre-synthesize intro audio |
| `/foreplay-on` | Enable intro before each message |
| `/foreplay-off` | Disable intro |
| `/foreplay-status` | Show foreplay state |
| `/quit` | Exit |

### Foreplay (intro audio)

You can prepare an audio intro that will be played before every message:

```
/foreplay Attention!
/foreplay-on
> Some important message    # plays "Attention!" first, then the message
/foreplay-off               # disable intro
```

### TTS engines

#### Vosk

Offline Russian TTS with 5 speakers.

```
/tts use vosk
/tts config speaker_id 2       # speakers 0–2 female, 3–4 male
```

#### Silero

Multi-language TTS powered by [Silero Models](https://github.com/snakers4/silero-models). Russian uses the latest `v5_4_ru` model with automatic stress and homograph resolution.

```
/tts use silero
/tts config                    # show all parameters
```

| Parameter | Default | Description |
|---|---|---|
| `language` | `ru` | Language (`ru`, `en`, `de`, `es`, `fr`) |
| `speaker` | `xenia` | Speaker voice (depends on language) |
| `sample_rate` | `48000` | Sample rate (8000, 24000, 48000) |
| `put_accent` | `true` | Auto stress placement (v5 Russian) |
| `put_yo` | `true` | Auto ё replacement (v5 Russian) |
| `put_stress_homo` | `true` | Resolve stress homographs (v5 Russian) |
| `put_yo_homo` | `true` | Resolve ё homographs (v5 Russian) |

**Russian speakers:** `aidar`, `baya`, `kseniya`, `xenia`, `eugene`
**English speakers:** `en_0` – `en_117` (118 voices)

Examples:

```
/tts config language en
/tts config speaker en_5
/tts config sample_rate 24000
/tts config put_accent false
```

## Adding a custom TTS engine

### 1. Create engine class

Create a new file in `tts/engines/`, for example `tts/engines/my_engine.py`:

```python
from tts.base import TTSEngine


class MyTTSEngine(TTSEngine):
    name = "my-tts"
    description = "My custom TTS engine"

    def get_config_schema(self) -> dict[str, dict]:
        """Define configurable parameters.

        Each parameter is a dict with keys:
          - type:        Python type (int, float, str)
          - default:     Default value
          - description: Shown in /tts config output
          - min, max:    (optional) Bounds for numeric types
        """
        return {
            "speed": {
                "type": float,
                "default": 1.0,
                "min": 0.5,
                "max": 2.0,
                "description": "Speech speed multiplier",
            },
        }

    def synthesize(self, text: str, output_path: str) -> None:
        """Synthesize text and write a WAV file to output_path."""
        speed = self.get_config_value("speed")
        # ... your TTS logic here ...
        # Must produce a valid WAV file at output_path
```

### 2. Register the engine

Open `main.py` and add your engine to `build_registry()`:

```python
from tts.engines.my_engine import MyTTSEngine

def build_registry() -> TTSRegistry:
    registry = TTSRegistry()
    registry.register(VoskTTSEngine())
    registry.register(MyTTSEngine())
    return registry
```

### 3. Use it

```
/tts list              # verify it appears
/tts use my-tts        # activate
/tts config speed 1.5  # configure
```

## Project structure

```
vtm/
├── main.py                     # REPL and command handling
├── web_server.py               # Web interface for remote input
├── requirements.txt
├── audio/
│   └── player.py               # Audio output to selected device
└── tts/
    ├── base.py                 # TTSEngine abstract base class
    ├── registry.py             # Engine registry
    └── engines/
        ├── vosk_engine.py      # Vosk TTS implementation
        └── silero_engine.py    # Silero TTS implementation
```

## License

MIT
