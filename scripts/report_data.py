import json
from pathlib import Path


BUNDLE = Path(__file__).resolve().parents[1] / "stay_safe" / "stay-safe-v1.json"


def without_finding_warnings():
    data = json.loads(BUNDLE.read_bytes())
    data.pop("finding_warnings", None)
    return json.dumps(data).encode()


def report_bundle(directory):
    path = Path(directory) / BUNDLE.name
    path.write_bytes(without_finding_warnings())
    return str(path)
