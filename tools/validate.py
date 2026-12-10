"""Validate a local demo manifest and its audio files without third-party packages."""

import argparse
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
DOMAINS = {"speech", "music", "environment"}
METHODS = {
    "reconstruction": {"reference", "dac", "sat", "snac", "wnac"},
    "generation": {
        "reference", "dac_next_stage", "dac_next_token", "sat", "snac",
        "sequential", "reordered", "blockwise", "balanced",
    },
}
PATH_PATTERN = re.compile(r"audio/[a-zA-Z0-9_./-]+\.(wav|mp3|ogg|m4a|flac)\Z", re.I)


def validate(data, root=ROOT, require_audio=False):
    """Return sample counts; reject broken paths, symlinks and invalid rows."""
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Manifest version must be 1.")
    paper = data.get("paper_url")
    if "paper_url" not in data:
        raise ValueError("paper_url must be an HTTPS URL or null.")
    if paper is not None:
        if not isinstance(paper, str):
            raise ValueError("paper_url must be an HTTPS URL or null.")
        parts = urlsplit(paper)
        if parts.scheme != "https" or not parts.netloc or parts.username or parts.password:
            raise ValueError("paper_url must be an HTTPS URL without credentials.")

    root = Path(root).resolve()
    counts = {}
    for section, methods in METHODS.items():
        rows = data.get(section)
        if not isinstance(rows, list):
            raise ValueError(f"{section} must be an array.")
        ids = set()
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError(f"Invalid {section} row.")
            identifier = row.get("id")
            if not isinstance(identifier, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", identifier):
                raise ValueError(f"Invalid ID in {section}.")
            if identifier in ids:
                raise ValueError(f"Duplicate ID: {section}/{identifier}.")
            ids.add(identifier)
            if not isinstance(row.get("title"), str) or not row["title"].strip():
                raise ValueError(f"Missing title: {identifier}.")
            if row.get("domain") not in DOMAINS:
                raise ValueError(f"Invalid domain: {identifier}.")
            rate = row.get("bitrate_kbps")
            if type(rate) not in (int, float) or not math.isfinite(rate) or rate <= 0:
                raise ValueError(f"Invalid bitrate: {identifier}.")
            for field in ("caption", "settings"):
                if field in row and not isinstance(row[field], str):
                    raise ValueError(f"{field} must be text: {identifier}.")
            if section == "generation" and not row.get("settings", "").strip():
                raise ValueError(f"Missing generation settings: {identifier}.")
            audio = row.get("audio")
            if not isinstance(audio, dict) or "reference" not in audio or len(audio) < 2:
                raise ValueError(f"Reference and at least one output are required: {identifier}.")
            for method, value in audio.items():
                if method not in methods:
                    raise ValueError(f"Unknown method: {section}/{method}.")
                if not isinstance(value, str) or not PATH_PATTERN.fullmatch(value) or any(
                    part in ("", ".", "..") for part in value.split("/")
                ):
                    raise ValueError(f"Audio must have a safe relative audio/ path: {identifier}/{method}.")
                path = root
                for part in value.split("/"):
                    path = path / part
                    if path.is_symlink():
                        raise ValueError(f"Symlink audio is not allowed: {identifier}/{method}.")
                if not path.is_file() or path.stat().st_size == 0:
                    raise ValueError(f"Audio file missing or empty: {value}.")
                if path.stat().st_size >= 100 * 1024 * 1024:
                    raise ValueError(f"Audio file is too large for an ordinary Git commit: {value}.")
        counts[section] = len(rows)
    if require_audio and not sum(counts.values()):
        raise ValueError("No audio examples have been added yet.")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-audio", action="store_true", help="Fail if both sections are empty.")
    args = parser.parse_args()
    try:
        data = json.loads((ROOT / "samples.json").read_text(encoding="utf-8"))
        counts = validate(data, require_audio=args.require_audio)
    except (ValueError, OSError, TypeError) as error:
        parser.exit(1, f"Validation failed: {error}\n")
    print(f"Manifest OK: {counts['reconstruction']} reconstruction, {counts['generation']} generation examples.")
    if not sum(counts.values()):
        print("Page structure is ready; add real audio before publishing the listening demo.")


if __name__ == "__main__":
    main()
