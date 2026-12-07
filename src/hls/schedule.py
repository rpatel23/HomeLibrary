"""The HLS class schedule: valid class codes and their titles.

The schedule JSON is maintained outside this repo. Its path comes from
HLS_SCHEDULE_PATH, read from the environment or from .env at the project root.

Shape: {"HLS": {"version": "0.7", "categories": [{"code", "title", "subcategories"}]}}
where subcategories nests arbitrarily deep. A node repeats itself as its own first
subcategory, so codes are de-duplicated, keeping the shallowest title.

The schedule records no DDC numbers, so it can say a class is wrong but not which
class is right.
"""

import json
import os
from collections import namedtuple
from pathlib import Path

from dotenv import load_dotenv

ENV_VAR = "HLS_SCHEDULE_PATH"
_PROJECT_ROOT = Path(__file__).resolve().parents[2]

#: version: str, codes: {"810": "American literature", ...}, path: Path
Schedule = namedtuple("Schedule", "version codes path")


class ScheduleError(Exception):
    """The schedule is configured but could not be loaded."""


def _flatten(nodes, out):
    for node in nodes:
        try:
            out.setdefault(str(node["code"]).strip(), str(node["title"]).strip())
            _flatten(node.get("subcategories", []), out)
        except (TypeError, KeyError) as e:
            raise ScheduleError(f"malformed category node: {node!r} ({e})") from None


def load(path=None):
    """Load the schedule, or return None if HLS_SCHEDULE_PATH isn't set.

    Raises ScheduleError when a path is configured but unusable, so callers can
    treat the schedule as optional but a broken one as worth reporting.
    """
    if path is None:
        load_dotenv(_PROJECT_ROOT / ".env")  # real env vars win over the file
        raw = (os.environ.get(ENV_VAR) or "").strip()
        if not raw:
            return None
        path = raw
    path = Path(path)

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ScheduleError(
            f"{ENV_VAR} points at a file that doesn't exist:\n  {path}\n"
            "Fix the path in .env (see the README)."
        ) from None
    except OSError as e:
        raise ScheduleError(f"could not read {path}: {e}") from None
    except json.JSONDecodeError as e:
        raise ScheduleError(f"{path} is not valid JSON: {e}") from None

    try:
        root = data["HLS"]
        categories = root["categories"]
    except (TypeError, KeyError):
        raise ScheduleError(f"{path} has no 'HLS.categories'") from None

    codes = {}
    _flatten(categories, codes)
    if not codes:
        raise ScheduleError(f"{path} contains no classes")
    return Schedule(str(root.get("version", "unknown")), codes, path)
