"""The HLS schedule: class codes and their titles.

The schedule is a JSON tree maintained outside this repo. Its path comes from
``HLS_SCHEDULE_PATH``, read from the environment or from a ``.env`` file at the
project root (see ``.env.example``).

File shape::

    {"HLS": {"version": "0.7", "categories": [
        {"code": "800", "title": "Literature", "subcategories": [...]}, ...]}}

``subcategories`` nests arbitrarily deep, and a node conventionally repeats itself
as its own first subcategory, so codes are de-duplicated on load.

Note the schedule records no DDC numbers, so it cannot map a DDC number to an HLS
class. It only answers "is this a real HLS code, and what is it called".
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

ENV_VAR = "HLS_SCHEDULE_PATH"

# src/hls/schedule.py -> project root
_PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ScheduleError(Exception):
    """The schedule is configured but could not be loaded."""


class Schedule:
    """A loaded HLS schedule."""

    def __init__(self, version, codes, path):
        self.version = version
        self.codes = codes  # {"810": "American literature", ...}
        self.path = path

    def __contains__(self, code):
        return str(code).strip() in self.codes

    def title(self, code):
        """The class title for ``code``, or None if it isn't in the schedule."""
        return self.codes.get(str(code).strip())

    def unknown(self, codes):
        """Those of ``codes`` that aren't in the schedule, in first-seen order."""
        seen, out = set(), []
        for c in codes:
            c = str(c).strip()
            if c and c not in self.codes and c not in seen:
                seen.add(c)
                out.append(c)
        return out

    def __len__(self):
        return len(self.codes)

    def __repr__(self):
        return f"<Schedule {self.version} with {len(self.codes)} codes>"


def _flatten(nodes, out, where="HLS.categories"):
    """Walk the category tree, keeping the shallowest title for each code."""
    if not isinstance(nodes, list):
        raise ScheduleError(f"{where} should be a list, found {type(nodes).__name__}")
    for i, node in enumerate(nodes):
        at = f"{where}[{i}]"
        if not isinstance(node, dict):
            raise ScheduleError(f"{at} should be an object, found {type(node).__name__}")
        if "code" not in node or "title" not in node:
            raise ScheduleError(f"{at} is missing 'code' or 'title'")
        out.setdefault(str(node["code"]).strip(), str(node["title"]).strip())
        if "subcategories" in node:
            _flatten(node["subcategories"], out, f"{at}.subcategories")


def schedule_path():
    """The configured schedule path, or None if ``HLS_SCHEDULE_PATH`` isn't set.

    Loads ``.env`` from the project root first. Real environment variables win, so
    ``HLS_SCHEDULE_PATH=... uv run hls-labels ...`` overrides the file.
    """
    load_dotenv(_PROJECT_ROOT / ".env")
    raw = (os.environ.get(ENV_VAR) or "").strip()
    return Path(raw) if raw else None


def load(path=None):
    """Load the schedule.

    Returns None when no path is configured, so callers can treat the schedule as
    optional. Raises ScheduleError when a path *is* configured but unusable.
    """
    path = Path(path) if path else schedule_path()
    if path is None:
        return None

    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ScheduleError(
            f"{ENV_VAR} points at a file that doesn't exist:\n  {path}\n"
            "Fix the path in .env (see .env.example)."
        ) from None
    except OSError as e:
        raise ScheduleError(f"Could not read {path}: {e}") from None

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ScheduleError(f"{path} is not valid JSON: {e}") from None

    if not isinstance(data, dict) or "HLS" not in data:
        raise ScheduleError(f"{path} has no top-level 'HLS' key")
    root = data["HLS"]
    if not isinstance(root, dict) or "categories" not in root:
        raise ScheduleError(f"{path} has no 'HLS.categories'")

    codes = {}
    _flatten(root["categories"], codes)
    if not codes:
        raise ScheduleError(f"{path} contains no classes")

    return Schedule(str(root.get("version", "unknown")), codes, path)
