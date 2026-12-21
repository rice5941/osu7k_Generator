"""osu! stable の設定と 7K mania スキンを読み込む。"""
from __future__ import annotations

import base64
from pathlib import Path, PureWindowsPath

MAX_IMAGE_BYTES = 6 * 1024 * 1024
DEFAULT_KEYS = ["S", "D", "F", "Space", "J", "K", "L"]
LANES = "121S121"  # 7K の既定レーン種別
STAGE_DEFAULTS = {
    "stagebottom": "mania-stage-bottom",
    "stageleft": "mania-stage-left",
    "stageright": "mania-stage-right",
    "stagehint": "mania-stage-hint",
    "stagelight": "mania-stage-light",
}


def _read_text(path: Path) -> str:
    try:
        raw = path.read_bytes()
    except OSError:
        return ""
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp932", errors="replace")


def _to_int(value: str | None, default: int) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError, OverflowError):
        return default


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def settings(osu: Path) -> dict:
    """最も新しい osu!.*.cfg から必要な設定だけを返す。"""
    newest = max(Path(osu).glob("osu!.*.cfg"), key=_mtime, default=None)
    cfg: dict[str, str] = {}
    for line in (_read_text(newest) if newest else "").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.lstrip().startswith("#"):
            cfg[key.strip().lower()] = value.strip()
    keys = cfg.get("manialayouts7k", "").split()
    return {
        "skin": cfg.get("skin", ""),
        "speed": _to_int(cfg.get("maniaspeed"), 20),
        "keys": keys if len(keys) == 7 else list(DEFAULT_KEYS),
        "offset": _to_int(cfg.get("offset"), 0),
    }


def _mania_config(text: str) -> dict[str, str]:
    """Keys: 7 の [Mania] セクションを返す(複数あれば後のものを優先して統合)。"""
    sections: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for line in text.splitlines():
        line = line.split("//", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            current = None
            if line[1:-1].strip().lower() == "mania":
                current = {}
                sections.append(current)
        elif current is not None:
            key, sep, value = line.partition(":")
            if sep and key.strip():
                current[key.strip().lower()] = value.strip()
    merged: dict[str, str] = {}
    for section in sections:
        if _to_int(section.get("keys"), 0) == 7:
            merged.update(section)
    return merged


def _load_image(root: Path, name: str) -> tuple[str, int] | None:
    """root 配下の PNG の data URI と解像度倍率を返す。"""
    name = name.strip().strip('"').replace("\\", "/")
    # 絶対パス、ドライブ指定、代替データストリームを拒否する
    if not name or ":" in name or PureWindowsPath(name).anchor:
        return None
    if name.lower().endswith(".png"):
        name = name[:-4]
    for suffix in ("@2x", "", "-0@2x", "-0"):
        try:
            # resolve() で .. とシンボリックリンクを展開してから範囲を検査する
            path = (root / f"{name}{suffix}.png").resolve(strict=True)
            if (
                not path.is_relative_to(root)
                or path.suffix.lower() != ".png"
                or not path.is_file()
            ):
                continue
            with path.open("rb") as file:
                data = file.read(MAX_IMAGE_BYTES + 1)
        except (OSError, ValueError, RuntimeError):
            continue
        if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) <= MAX_IMAGE_BYTES:
            uri = "data:image/png;base64," + base64.b64encode(data).decode("ascii")
            return uri, 2 if "@2x" in suffix else 1
    return None


def load_skin(folder: Path) -> dict:
    """スキンフォルダーから 7K の設定と画像を読み込む。"""
    root = Path(folder).resolve()
    text = _read_text(root / "skin.ini")
    config = _mania_config(text)
    fonts = {}
    section = ""
    for line in text.splitlines():
        line = line.split("//", 1)[0].strip()
        if line.startswith("["):
            section = line.lower()
        elif section == "[fonts]" and ":" in line:
            key, value = line.split(":", 1)
            fonts[key.strip().lower()] = value.strip()

    defaults = dict(STAGE_DEFAULTS)
    for i, lane in enumerate(LANES):
        for part in ("", "H", "L", "T"):
            defaults[f"noteimage{i}{part.lower()}"] = f"mania-note{lane}{part}"
        for part in ("", "D"):
            defaults[f"keyimage{i}{part.lower()}"] = f"mania-key{lane}{part}"

    prefix = fonts.get("scoreprefix", "score")
    for glyph in ("0", "1", "dot", "percent"):
        defaults[f"score-{glyph}"] = f"{prefix}-{glyph}"
    cache: dict[str, tuple[str, int] | None] = {}
    images: dict[str, str] = {}
    density = {}
    for key, default in defaults.items():
        name = config.get(key) or default
        if name not in cache:
            cache[name] = _load_image(root, name)
        if cache[name] is not None:
            images[key], density[key] = cache[name]
    return {"config": config, "images": images, "density": density,
            "scoreOverlap": _to_int(fonts.get("scoreoverlap"), 0)}
