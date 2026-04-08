import sounddevice as sd
import soundfile as sf


def list_output_devices() -> list[tuple[int, str]]:
    """Return list of (index, name) for output-capable audio devices."""
    devices = sd.query_devices()
    result = []
    for i, d in enumerate(devices):
        if d["max_output_channels"] > 0:
            result.append((i, d["name"]))
    return result


def find_virtual_cable() -> int | None:
    """Try to find VB-Audio Virtual Cable device index."""
    for idx, name in list_output_devices():
        if "cable" in name.lower() and "input" in name.lower():
            return idx
    return None


def play_audio(file_path: str, device_index: int | None = None) -> None:
    """Play a WAV file to the specified output device."""
    data, samplerate = sf.read(file_path)
    kwargs = {"samplerate": samplerate, "blocking": True}
    if device_index is not None:
        kwargs["device"] = device_index
    sd.play(data, **kwargs)
    sd.wait()
