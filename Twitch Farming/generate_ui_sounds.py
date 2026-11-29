import math
import random
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 22050


def _soft_envelope(t, attack, release, duration):
    attack_gain = min(1.0, t / max(attack, 0.0001))
    release_gain = min(1.0, max(0.0, (duration - t) / max(release, 0.0001)))
    return attack_gain * release_gain


def _tone(t, frequency, phase=0.0):
    return math.sin((math.tau * frequency * t) + phase)


def _click(t):
    duration = 0.145
    envelope = _soft_envelope(t, 0.012, 0.075, duration) * math.exp(-t * 18.0)
    body = 0.66 * _tone(t, 430.0) + 0.24 * _tone(t, 215.0) + 0.10 * _tone(t, 860.0)
    texture = 0.055 * _tone(t, 1450.0, 0.4) * math.exp(-t * 70.0)
    return (body + texture) * envelope * 0.12


def _toggle(t):
    first = _soft_envelope(t, 0.018, 0.105, 0.125) * math.exp(-t * 9.0)
    second_t = t - 0.075
    second = 0.0
    if second_t >= 0.0:
        second = 0.48 * _soft_envelope(second_t, 0.018, 0.11, 0.16) * math.exp(-second_t * 8.0)
    first_tone = (0.72 * _tone(t, 310.0) + 0.28 * _tone(t, 465.0)) * first
    second_tone = (0.72 * _tone(max(0.0, second_t), 370.0) + 0.28 * _tone(max(0.0, second_t), 555.0)) * second
    return (first_tone + second_tone) * 0.095


def _chime_note(t, start, frequency, amplitude, duration):
    local = t - start
    if local < 0.0 or local > duration:
        return 0.0
    envelope = _soft_envelope(local, 0.032, 0.38, duration)
    envelope *= math.exp(-local * 2.4)
    tone = _tone(local, frequency) + 0.14 * _tone(local, frequency * 2.0, 0.15)
    return tone * envelope * amplitude


def _notification(t):
    duration = 0.82
    signal = _chime_note(t, 0.0, 392.0, 0.20, 0.55)
    signal += _chime_note(t, 0.16, 523.25, 0.17, 0.60)
    signal += _chime_note(t, 0.34, 587.33, 0.12, 0.43)
    return signal * _soft_envelope(t, 0.014, 0.22, duration) * 0.42


def _success(t):
    duration = 1.04
    signal = _chime_note(t, 0.0, 392.0, 0.14, 0.72)
    signal += _chime_note(t, 0.18, 493.88, 0.135, 0.76)
    signal += _chime_note(t, 0.38, 587.33, 0.105, 0.64)
    return signal * _soft_envelope(t, 0.018, 0.32, duration) * 0.48


def _error(t):
    duration = 0.52
    first = _soft_envelope(t, 0.028, 0.20, 0.31) * math.exp(-t * 3.2)
    second_t = t - 0.19
    second = 0.0
    if second_t >= 0.0:
        second = _soft_envelope(second_t, 0.035, 0.22, 0.33) * math.exp(-second_t * 3.0)
    signal = 0.18 * _tone(t, 293.66) * first
    if second_t >= 0.0:
        signal += 0.14 * _tone(second_t, 246.94) * second
    return signal * _soft_envelope(t, 0.02, 0.22, duration) * 0.65


def _write_sound(path, duration, render, seed):
    rng = random.Random(seed)
    samples = []
    previous_noise = 0.0
    sample_count = int(SAMPLE_RATE * duration)
    for index in range(sample_count):
        t = index / SAMPLE_RATE
        value = render(t)
        raw_noise = (rng.random() * 2.0) - 1.0
        previous_noise = (previous_noise * 0.82) + (raw_noise * 0.18)
        if render is _click:
            value += previous_noise * 0.006 * math.exp(-t * 55.0)
        value = max(-0.95, min(0.95, value))
        samples.append(struct.pack("<h", int(value * 32767.0)))
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(b"".join(samples))


def generate_sounds(destination):
    root = Path(destination)
    _write_sound(root / "click.wav", 0.145, _click, 11)
    _write_sound(root / "toggle.wav", 0.235, _toggle, 22)
    _write_sound(root / "notification.wav", 0.82, _notification, 33)
    _write_sound(root / "success.wav", 1.04, _success, 44)
    _write_sound(root / "error.wav", 0.52, _error, 55)


if __name__ == "__main__":
    generate_sounds(Path(__file__).resolve().parent / "assets" / "sounds")
