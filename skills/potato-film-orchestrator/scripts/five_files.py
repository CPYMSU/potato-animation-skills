"""Create a new offline project without touching existing files."""
import argparse
import json
from pathlib import Path
import re


def validate_id(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError("Invalid shot ID")
    return name


def read_prompt(root, name):
    path = root / "05-kling" / (validate_id(name) + ".json")
    if not path.is_file():
        raise ValueError(f"Missing {path}. Write this shot only. No storyboard fallback.")
    item = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(item, dict) or set(item) != {"shot", "prompt"} or item["shot"] != name:
        raise ValueError(f"{path}: expected only matching shot and prompt")
    line = item["prompt"]
    if not isinstance(line, str) or not line.strip() or len(line.strip().splitlines()) != 1:
        raise ValueError(f"{path}: write one nonempty line for this shot")
    return line.strip() + "\n"


def create(root, name):
    validate_id(name)
    root.mkdir(parents=True, exist_ok=False)
    docs = {
        "01-world.md": "# 世界觀設定集\n\n只記作者已確立的地理、時代、制度及能力限制。\n",
        "02-characters.md": "# 角色設定集\n\n角色 ID、外貌、服裝、關係、定稿圖與適用版本。\n",
        "03-script.md": "# 劇本\n\n場次、地點與時間。分開寫可見動作、台詞和必要聲音。\n"
    }
    for path, text in docs.items():
        (root/path).write_text(text, encoding="utf8")
    (root/"05-kling").mkdir()
    shot = dict(shot=name, frames=0, camera="", opening="", beats=[], sound=[], ending="")
    for path, data in [
        (root/f"04-{name}.json", dict(mode="first", first_frame="", aspect="16:9", style="", shots=[shot])),
        (root/"05-kling"/f"{name}.json", dict(shot=name, prompt=""))
    ]:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_project", type=Path)
    parser.add_argument("shot")
    args = parser.parse_args()
    create(args.new_project, args.shot)
