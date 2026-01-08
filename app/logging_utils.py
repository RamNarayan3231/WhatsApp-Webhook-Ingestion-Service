import json
from datetime import datetime

def log_event(**kwargs):
    base = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "level": "INFO"
    }
    base.update(kwargs)
    print(json.dumps(base))
