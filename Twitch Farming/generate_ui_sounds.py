import math
import random
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 44100
MASTER_GAIN = 0.68
FELT = {
    "base": 196.0,
    "ratios": (1.0, 2.76, 4.63, 7.17),
    "levels": (0.067, 0.021, 0.008, 0.003),
    "decays": (0.18, 0.11, 0.072, 0.043),
    "attack": 0.006,
    "contact": 1350.0,
    "contact_decay": 0.034,
    "contact_level": 0.073,
}


def strike(note=0, force=1.0, damping=1.0, offset=0.0, contact=1.0):
    material = FELT
    base = material["base"] * (2.0 ** (note / 12.0))
    layers = []
    for index, ratio in enumerate(material["ratios"]):
        layers.append({
            "kind": "tone",
            "frequency": base * ratio,
            "attack": material["attack"] * (1.0 + index * 0.12),
            "decay": material["decays"][index] * damping,
            "peak": material["levels"][index] * force,
            "offset": offset,
        })
    layers.append({
        "kind": "noise",
        "filter_frequency": material["contact"],
        "filter_to": material["contact"] * 0.72,
        "filter_q": 0.75,
        "attack": material["attack"] * 0.55,
        "decay": material["contact_decay"] * damping,
        "peak": material["contact_level"] * force * contact,
        "offset": offset,
    })
    return layers


def make_layers(role):
    if role == "click":
        return strike()
    if role == "toggle":
        return strike(force=0.57, damping=0.47) + strike(note=5, force=0.76, damping=0.67, offset=0.045)
    if role == "notification":
        return strike(note=7, force=0.77, damping=1.22, contact=0.62)
    if role == "success":
        return strike(force=0.65, damping=0.8) + strike(note=7, force=0.79, offset=0.125)
    if role == "error":
        return strike(note=-2, force=0.67, damping=0.72, contact=0.7) + strike(note=-5, force=0.59, damping=0.86, offset=0.155, contact=0.65)
    raise ValueError("Unknown sound role: " + str(role))


def smooth_attack(t, duration):
    x = max(0.0, min(1.0, t / max(0.0001, duration)))
    return x * x * (3.0 - (2.0 * x))


def envelope(t, attack, decay):
    if t < attack:
        return smooth_attack(t, attack)
    return math.exp(-6.907755278982137 * (t - attack) / max(0.001, decay))


def bandpass_coefficients(frequency, sample_rate, q):
    omega = (2.0 * math.pi * min(sample_rate * 0.45, max(10.0, frequency))) / sample_rate
    cosine = math.cos(omega)
    alpha = math.sin(omega) / (2.0 * q)
    a0 = 1.0 + alpha
    return alpha / a0, 0.0, -alpha / a0, (-2.0 * cosine) / a0, (1.0 - alpha) / a0


def render(layers, seed):
    duration = max((layer["offset"] + layer["attack"] + layer["decay"] for layer in layers), default=0.0) + 0.045
    count = int(math.ceil(duration * SAMPLE_RATE))
    mix = [0.0] * count
    randomizer = random.Random(seed)
    for layer in layers:
        start = int(layer["offset"] * SAMPLE_RATE)
        total = min(count - start, int(math.ceil((layer["attack"] + layer["decay"] + 0.02) * SAMPLE_RATE)))
        phase = 0.0
        x1 = x2 = y1 = y2 = 0.0
        b0, b1, b2, a1, a2 = 1.0, 0.0, 0.0, 0.0, 0.0
        for index in range(total):
            local_time = index / SAMPLE_RATE
            env = envelope(local_time, layer["attack"], layer["decay"])
            if layer["kind"] == "tone":
                phase += layer["frequency"] / SAMPLE_RATE
                sample = math.sin(phase * math.tau)
            else:
                if index % 64 == 0:
                    progress = min(1.0, local_time / (layer["attack"] + layer["decay"]))
                    frequency = layer["filter_frequency"] * ((layer["filter_to"] / layer["filter_frequency"]) ** progress)
                    b0, b1, b2, a1, a2 = bandpass_coefficients(frequency, SAMPLE_RATE, layer["filter_q"])
                x = randomizer.uniform(-1.0, 1.0)
                sample = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
                x2, x1 = x1, x
                y2, y1 = y1, sample
            mix[start + index] += sample * env * layer["peak"] * MASTER_GAIN
    fade_samples = min(int(SAMPLE_RATE * 0.018), count)
    for index in range(count):
        if index >= count - fade_samples:
            fade_progress = (count - 1 - index) / max(1, fade_samples - 1)
            mix[index] *= smooth_attack(fade_progress, 1.0)
        mix[index] = max(-0.95, min(0.95, mix[index]))
    return mix


def write_wav(path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = b"".join(struct.pack("<h", int(sample * 32767.0)) for sample in samples)
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(payload)


def generate_sounds(destination):
    root = Path(destination)
    roles = ("click", "toggle", "notification", "success", "error")
    for index, role in enumerate(roles, start=1):
        write_wav(root / (role + ".wav"), render(make_layers(role), 2400 + index * 101))
    license_source = Path(__file__).resolve().with_name("QUIET-FX-LICENSE.txt")
    if license_source.is_file():
        (root / license_source.name).write_text(license_source.read_text(encoding="utf-8"), encoding="utf-8")


if __name__ == "__main__":
    generate_sounds(Path(__file__).resolve().parent / "assets" / "sounds")
