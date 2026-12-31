"""
Small JSON files on disk
"""

import json


def read_list(path):

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except ValueError:
        # Keep the damaged file, so saving later does not wipe it out.
        path.replace(path.with_suffix(".damaged"))
        return []

    return data if isinstance(data, list) else []


def write_list(path, items):

    temp_file = path.with_suffix(".tmp")
    temp_file.write_text(
        json.dumps(items, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    temp_file.replace(path)
