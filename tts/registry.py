from tts.base import TTSEngine


class TTSRegistry:
    """Registry for TTS engines."""

    def __init__(self):
        self._engines: dict[str, TTSEngine] = {}
        self._active: str | None = None

    def register(self, engine: TTSEngine) -> None:
        self._engines[engine.name] = engine
        if self._active is None:
            self._active = engine.name

    def get_active(self) -> TTSEngine | None:
        if self._active is None:
            return None
        return self._engines.get(self._active)

    def set_active(self, name: str) -> str:
        if name not in self._engines:
            available = ", ".join(self._engines.keys()) or "(none)"
            return f"Unknown engine '{name}'. Available: {available}"
        self._active = name
        return f"Active TTS engine: {name}"

    def list_engines(self) -> list[str]:
        return [
            f"{'* ' if name == self._active else '  '}{name} - {engine.description}"
            for name, engine in self._engines.items()
        ]
