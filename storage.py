import copy
import json
import os
import tempfile

DEFAULT_BABIES = [
    {
        "id": "b1",
        "name": "لين",
        "birth_date": "2026-10-15",
        "weight": "5.4",
        "vaccines": {},
        "care_log": [],
    }
]


def get_data_file_path() -> str:
    base = os.getenv("FLET_APP_STORAGE_DATA") or tempfile.gettempdir()
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "reaya_babies_data.json")


async def load_babies(page):
    try:
        path = get_data_file_path()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and len(data) > 0:
                return data
    except Exception as e:
        print(f"[storage] load failed: {e}")
    return copy.deepcopy(DEFAULT_BABIES)


async def save_babies(page, babies_list):
    try:
        path = get_data_file_path()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(babies_list, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[storage] save failed: {e}")