import base64
import json
from pathlib import Path

SOURCE_FILE = "kenney_ui_audio_base64.json"
SOURCE_NAMES = {
    "click1.wav": "kenney_click1.wav",
    "click2.wav": "kenney_click2.wav",
    "click3.wav": "kenney_click3.wav",
    "rollover1.wav": "kenney_rollover1.wav",
    "rollover2.wav": "kenney_rollover2.wav",
    "switch1.wav": "kenney_switch1.wav",
    "switch2.wav": "kenney_switch2.wav",
    "mouserelease1.wav": "kenney_mouserelease1.wav",
}


def generate_sounds(destination):
    root = Path(destination)
    source_path = root / SOURCE_FILE
    if not source_path.is_file():
        raise FileNotFoundError("Kenney UI Audio source archive is missing.")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if source.get("license") != "CC0-1.0":
        raise ValueError("Unexpected Kenney sound license.")
    files = source.get("files")
    if not isinstance(files, dict):
        raise ValueError("Kenney sound archive is invalid.")
    for original, target in SOURCE_NAMES.items():
        encoded = files.get(original)
        if not isinstance(encoded, str) or not encoded:
            raise ValueError("Missing Kenney sound: " + original)
        (root / target).write_bytes(base64.b64decode(encoded))
    (root / "KENNEY-CC0-LICENSE.txt").write_text(
        "Kenney UI Audio by Kenney Vleugels (Kenney.nl).\n"
        "Source: https://kenney.nl/assets/ui-audio\n"
        "License: Creative Commons Zero (CC0 1.0).\n",
        encoding="utf-8"
    )


if __name__ == "__main__":
    generate_sounds(Path(__file__).resolve().parent / "assets" / "sounds")
