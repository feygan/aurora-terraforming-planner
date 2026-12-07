"""Line-delimited JSON bridge for the offline desktop planner."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from planner_api import dispatch
from source import ArchiveError


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    for line in sys.stdin:
        request_id = None
        try:
            request = json.loads(line)
            if not isinstance(request, dict):
                raise ValueError("Expected a request object.")
            request_id = request.get("id")
            op, args = request.get("op"), request.get("args", {})
            if not isinstance(op, str) or not isinstance(args, dict):
                raise ValueError("Expected an operation and its arguments.")
            result = dispatch(op, args)
            reply = {"id": request_id, "ok": True, "result": result}
            encoded = json.dumps(reply, ensure_ascii=False, allow_nan=False)
        except ArchiveError as error:
            encoded = json.dumps({"id": request_id, "ok": False,
                                  "error": {"code": error.code, "message": str(error)}})
        except (ValueError, TypeError, OverflowError):
            encoded = json.dumps({"id": request_id, "ok": False,
                                  "error": {"code": "invalid_data", "message": "The planner could not read this request or its data."}})
        except Exception:
            encoded = json.dumps({"id": request_id, "ok": False, "error": {
                "code": "forecast_error", "message": "The planner could not complete this operation. Refresh the save and try again."}})
        print(encoded, flush=True)


if __name__ == "__main__":
    main()
