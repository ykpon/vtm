import torch
import soundfile as sf

from tts.base import TTSEngine

SPEAKERS = {
    "ru": ["aidar", "baya", "kseniya", "xenia", "eugene"],
    "en": [f"en_{i}" for i in range(118)],
    "de": [f"de_{i}" for i in range(5)],
    "es": [f"es_{i}" for i in range(3)],
    "fr": [f"fr_{i}" for i in range(6)],
}

MODELS = {
    "ru": "v5_4_ru",
    "en": "v3_en",
    "de": "v3_de",
    "es": "v3_es",
    "fr": "v3_fr",
}

# v5 models support additional parameters for stress/homograph handling
V5_MODELS = {"v5_4_ru", "v5_3_ru", "v5_2_ru", "v5_1_ru", "v5_ru"}

SAMPLE_RATES = [8000, 24000, 48000]


class SileroTTSEngine(TTSEngine):
    name = "silero"
    description = "Silero TTS (multi-language, multi-speaker, v5_4_ru)"

    def __init__(self):
        super().__init__()
        self._model = None
        self._loaded_model_id = None

    def _ensure_loaded(self, language: str):
        model_id = MODELS.get(language)
        if model_id is None:
            raise ValueError(f"Unsupported language '{language}'. Available: {', '.join(MODELS)}")
        if self._model is not None and self._loaded_model_id == model_id:
            return
        print(f"Loading Silero model '{model_id}' for language '{language}'...")
        self._model, _ = torch.hub.load(
            repo_or_dir="snakers4/silero-models",
            model="silero_tts",
            language=language,
            speaker=model_id,
        )
        self._loaded_model_id = model_id
        print("Model loaded.")

    def get_config_schema(self) -> dict[str, dict]:
        return {
            "language": {
                "type": str,
                "default": "ru",
                "description": f"Language ({', '.join(MODELS)})",
            },
            "speaker": {
                "type": str,
                "default": "xenia",
                "description": "Speaker name (depends on language)",
            },
            "sample_rate": {
                "type": int,
                "default": 48000,
                "min": 8000,
                "max": 48000,
                "description": "Sample rate (8000, 24000, 48000)",
            },
            "put_accent": {
                "type": bool,
                "default": True,
                "description": "Auto stress placement (v5 Russian)",
            },
            "put_yo": {
                "type": bool,
                "default": True,
                "description": "Auto yo (ё) replacement (v5 Russian)",
            },
            "put_stress_homo": {
                "type": bool,
                "default": True,
                "description": "Resolve stress homographs (v5 Russian)",
            },
            "put_yo_homo": {
                "type": bool,
                "default": True,
                "description": "Resolve yo homographs (v5 Russian)",
            },
        }

    def set_config(self, key: str, value: str) -> str:
        if key == "language":
            if value not in MODELS:
                return f"Unknown language '{value}'. Available: {', '.join(MODELS)}"
            result = super().set_config(key, value)
            # Reset speaker to first available for this language
            speakers = SPEAKERS.get(value, [])
            if speakers:
                self._config["speaker"] = speakers[0]
                result += f"\n  speaker reset to '{speakers[0]}'"
            return result

        if key == "speaker":
            lang = self.get_config_value("language")
            speakers = SPEAKERS.get(lang, [])
            if speakers and value not in speakers:
                hint = ", ".join(speakers[:10])
                if len(speakers) > 10:
                    hint += f", ... ({len(speakers)} total)"
                return f"Unknown speaker '{value}' for language '{lang}'. Available: {hint}"
            self._config[key] = value
            return f"Set speaker = {value}"

        if key == "sample_rate":
            try:
                rate = int(value)
            except ValueError:
                return f"Invalid value '{value}' for sample_rate (expected int)"
            if rate not in SAMPLE_RATES:
                return f"sample_rate must be one of {SAMPLE_RATES}"
            self._config[key] = rate
            return f"Set sample_rate = {rate}"

        if key in ("put_accent", "put_yo", "put_stress_homo", "put_yo_homo"):
            lower = value.lower()
            if lower in ("true", "1", "on", "yes"):
                self._config[key] = True
                return f"Set {key} = True"
            elif lower in ("false", "0", "off", "no"):
                self._config[key] = False
                return f"Set {key} = False"
            return f"Invalid value '{value}' for '{key}' (expected true/false)"

        return super().set_config(key, value)

    def get_sample_rate(self) -> int:
        return self.get_config_value("sample_rate")

    def synthesize(self, text: str, output_path: str) -> None:
        language = self.get_config_value("language")
        speaker = self.get_config_value("speaker")
        sample_rate = self.get_config_value("sample_rate")

        self._ensure_loaded(language)

        model_id = MODELS[language]
        kwargs = dict(
            text=text,
            speaker=speaker,
            sample_rate=sample_rate,
        )

        if model_id in V5_MODELS:
            kwargs["put_accent"] = self.get_config_value("put_accent")
            kwargs["put_yo"] = self.get_config_value("put_yo")
            kwargs["put_stress_homo"] = self.get_config_value("put_stress_homo")
            kwargs["put_yo_homo"] = self.get_config_value("put_yo_homo")

        audio = self._model.apply_tts(**kwargs)

        sf.write(output_path, audio.numpy(), samplerate=sample_rate)
