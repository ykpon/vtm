from tts.base import TTSEngine


class VoskTTSEngine(TTSEngine):
    name = "vosk"
    description = "Vosk TTS (Russian, multi-speaker)"

    def __init__(self, model_name: str = "vosk-model-tts-ru-0.9-multi"):
        super().__init__()
        self._model_name = model_name
        self._model = None
        self._synth = None

    def _ensure_loaded(self):
        if self._model is None:
            from vosk_tts import Model, Synth
            print(f"Loading vosk model '{self._model_name}'...")
            self._model = Model(model_name=self._model_name)
            self._synth = Synth(self._model)
            print("Model loaded.")

    def get_config_schema(self) -> dict[str, dict]:
        return {
            "speaker_id": {
                "type": int,
                "default": 0,
                "min": 0,
                "max": 4,
                "description": "Speaker voice (0-4): 3 female, 2 male",
            },
        }

    def get_sample_rate(self) -> int:
        return 22050

    def synthesize(self, text: str, output_path: str) -> None:
        self._ensure_loaded()
        speaker_id = self.get_config_value("speaker_id")
        self._synth.synth(text, output_path, speaker_id=speaker_id)
