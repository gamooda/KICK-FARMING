import math
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 44100
MASTER_GAIN = 0.82

CUES = {
    "tap": (
        (329.63, 0.0, 0.008, 0.11, 0.105, ((1.0, 1.0), (2.76, 0.16), (4.63, 0.035))),
        (196.0, 0.0, 0.014, 0.075, 0.026, ((1.0, 1.0), (1.5, 0.12))),
    ),
    "nav": (
        (293.66, 0.0, 0.038, 0.15, 0.058, ((1.0, 0.95), (2.0, 0.07))),
        (440.0, 0.055, 0.045, 0.15, 0.035, ((1.0, 1.0), (2.0, 0.05))),
    ),
    "card": (
        (261.63, 0.0, 0.012, 0.13, 0.075, ((1.0, 1.0), (2.0, 0.14), (3.0, 0.035))),
        (392.0, 0.035, 0.014, 0.12, 0.038, ((1.0, 1.0), (2.0, 0.08))),
    ),
    "action": (
        (349.23, 0.0, 0.022, 0.16, 0.058, ((1.0, 1.0), (2.0, 0.09))),
        (440.0, 0.075, 0.025, 0.17, 0.047, ((1.0, 1.0), (2.0, 0.07))),
        (523.25, 0.15, 0.03, 0.23, 0.038, ((1.0, 1.0), (2.0, 0.055))),
    ),
    "toggle_on": (
        (329.63, 0.0, 0.012, 0.095, 0.075, ((1.0, 1.0), (2.0, 0.09))),
        (440.0, 0.052, 0.018, 0.135, 0.062, ((1.0, 1.0), (2.0, 0.065))),
    ),
    "toggle_off": (
        (440.0, 0.0, 0.014, 0.105, 0.066, ((1.0, 1.0), (2.0, 0.07))),
        (329.63, 0.052, 0.019, 0.135, 0.068, ((1.0, 1.0), (2.0, 0.075))),
    ),
    "select": (
        (392.0, 0.0, 0.018, 0.12, 0.06, ((1.0, 1.0), (2.0, 0.08))),
        (493.88, 0.04, 0.024, 0.14, 0.043, ((1.0, 1.0), (2.0, 0.055))),
    ),
    "notification": (
        (349.23, 0.0, 0.06, 0.34, 0.045, ((1.0, 1.0), (2.0, 0.08))),
        (440.0, 0.14, 0.065, 0.36, 0.034, ((1.0, 1.0), (2.0, 0.055))),
        (523.25, 0.29, 0.07, 0.38, 0.026, ((1.0, 1.0), (2.0, 0.04))),
    ),
    "success": (
        (392.0, 0.0, 0.022, 0.25, 0.062, ((1.0, 1.0), (2.0, 0.10), (3.0, 0.025))),
        (493.88, 0.105, 0.025, 0.28, 0.052, ((1.0, 1.0), (2.0, 0.08))),
        (587.33, 0.21, 0.03, 0.34, 0.041, ((1.0, 1.0), (2.0, 0.055))),
    ),
    "error": (
        (293.66, 0.0, 0.028, 0.18, 0.052, ((1.0, 1.0), (2.0, 0.075))),
        (246.94, 0.125, 0.035, 0.24, 0.045, ((1.0, 1.0), (2.0, 0.055))),
    ),
}


def _smooth(value):
    x = max(0.0, min(1.0, value))
    return x * x * (3.0 - 2.0 * x)


def _envelope(time_value, attack, release):
    if time_value < attack:
        return _smooth(time_value / max(0.0001, attack))
    return math.exp(-6.907755278982137 * (time_value - attack) / max(0.001, release))


def _render(notes):
    duration = max(offset + attack + release for _, offset, attack, release, _, _ in notes) + 0.04
    sample_count = int(math.ceil(duration * SAMPLE_RATE))
    samples = [0.0] * sample_count
    for frequency, offset, attack, release, gain, partials in notes:
        start = int(offset * SAMPLE_RATE)
        count = min(sample_count - start, int(math.ceil((attack + release + 0.04) * SAMPLE_RATE)))
        for index in range(count):
            time_value = index / SAMPLE_RATE
            level = _envelope(time_value, attack, release)
            signal = 0.0
            phase = math.tau * frequency * time_value
            for ratio, weight in partials:
                signal += math.sin(phase * ratio) * weight
            samples[start + index] += signal * level * gain * MASTER_GAIN
    fade_count = min(int(SAMPLE_RATE * 0.014), sample_count)
    for index in range(sample_count):
        if index >= sample_count - fade_count:
            fade = (sample_count - 1 - index) / max(1, fade_count - 1)
            samples[index] *= _smooth(fade)
        samples[index] = max(-0.95, min(0.95, samples[index]))
    return samples


def _write_wav(path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"".join(struct.pack("<h", int(sample * 32767.0)) for sample in samples)
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(payload)


def generate_sounds(destination):
    root = Path(destination)
    for name, notes in CUES.items():
        _write_wav(root / (name + ".wav"), _render(notes))
    license_source = Path(__file__).resolve().with_name("QUIET-FX-LICENSE.txt")
    if license_source.is_file():
        (root / license_source.name).write_text(license_source.read_text(encoding="utf-8"), encoding="utf-8")


if __name__ == "__main__":
    generate_sounds(Path(__file__).resolve().parent / "assets" / "sounds")
