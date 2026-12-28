import json
import re
from pathlib import Path

DATA_DIR = Path("data")
OUTPUT_FILE = DATA_DIR / "transcript_index.json"

TIMESTAMP_RE = re.compile(
    r"(?:(\d{2,}):)?(\d{2}):(\d{2})[.,](\d{3})"
)


def timestamp_to_seconds(value: str) -> float:
    match = TIMESTAMP_RE.fullmatch(value.strip())
    if not match:
        return 0.0

    hours = int(match.group(1) or 0)
    minutes = int(match.group(2))
    seconds = int(match.group(3))
    milliseconds = int(match.group(4))

    return hours * 3600 + minutes * 60 + seconds + milliseconds / 1000


def clean_caption(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_vtt(path: Path):
    """Extract timestamped captions while reducing rolling-caption duplication."""
    captions = []

    try:
        content = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return captions

    lines = content.splitlines()
    i = 0
    previous_text = ""

    while i < len(lines):
        line = lines[i].strip()

        if "-->" not in line:
            i += 1
            continue

        parts = line.split("-->")
        if len(parts) != 2:
            i += 1
            continue

        start_text = parts[0].strip().split()[0]
        start = timestamp_to_seconds(start_text)

        i += 1
        caption_lines = []

        while i < len(lines) and lines[i].strip():
            current = lines[i].strip()

            if "-->" in current:
                break

            if not current.startswith(("NOTE", "STYLE", "REGION")):
                caption_lines.append(current)

            i += 1

        raw_text = clean_caption(" ".join(caption_lines))

        if not raw_text or raw_text == "[Music]":
            continue

        # Normalize whitespace and capitalization for comparison.
        normalized = re.sub(r"\s+", " ", raw_text).strip()
        previous_normalized = previous_text.lower()
        current_normalized = normalized.lower()

        # Skip exact duplicate rolling captions.
        if current_normalized == previous_normalized:
            continue

        # If the new caption starts with the complete previous caption,
        # retain only the new words.
        if (
            previous_normalized
            and current_normalized.startswith(previous_normalized + " ")
        ):
            text = normalized[len(previous_text):].strip()

        # If the previous caption starts with the current caption,
        # this caption adds no new information.
        elif (
            previous_normalized
            and previous_normalized.startswith(current_normalized + " ")
        ):
            continue

        else:
            # Remove a shared suffix/prefix when captions overlap.
            previous_words = previous_text.split()
            current_words = normalized.split()
            overlap = 0

            max_overlap = min(len(previous_words), len(current_words))

            for size in range(1, max_overlap + 1):
                left = [w.lower() for w in previous_words[-size:]]
                right = [w.lower() for w in current_words[:size]]

                if left == right:
                    overlap = size

            text = " ".join(current_words[overlap:]).strip()

        previous_text = normalized

        if text:
            captions.append({
                "t": start,
                "text": text,
            })

    return captions


def choose_subtitle_files():
    """Prefer original English captions, then ordinary English VTT."""
    files = sorted(DATA_DIR.glob("*.vtt"))
    selected = {}

    for path in files:
        video_id = path.name[:11]

        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            continue

        if ".en-orig.vtt" in path.name:
            priority = 0
        elif path.name.endswith(".en.vtt"):
            priority = 1
        elif ".en-" in path.name:
            priority = 2
        else:
            continue

        current = selected.get(video_id)

        if current is None or priority < current[0]:
            selected[video_id] = (priority, path)

    return {
        video_id: pair[1]
        for video_id, pair in selected.items()
    }


def build_segments(captions, window_seconds=30):
    """Group captions into 30-second windows with starting timestamps."""
    segments = []
    bucket = []
    bucket_start = None

    for caption in captions:
        if bucket_start is None:
            bucket_start = caption["t"]

        if caption["t"] - bucket_start >= window_seconds and bucket:
            segments.append({
                "t": round(bucket_start),
                "text": " ".join(item["text"] for item in bucket),
            })
            bucket = []
            bucket_start = caption["t"]

        bucket.append(caption)

    if bucket:
        segments.append({
            "t": round(bucket_start),
            "text": " ".join(item["text"] for item in bucket),
        })

    return segments


def main():
    subtitle_files = choose_subtitle_files()
    index = []

    for video_id, path in sorted(subtitle_files.items()):
        captions = parse_vtt(path)

        if not captions:
            print(f"WARNING: No captions parsed from {path.name}")
            continue

        segments = build_segments(captions)

        index.append({
            "video_id": video_id,
            "title": "",
            "segments": segments,
        })

        print(
            f"{video_id}: {len(captions)} captions, "
            f"{len(segments)} segments ({path.name})"
        )

    OUTPUT_FILE.write_text(
        json.dumps(index, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\nVideos indexed: {len(index)}")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Index size: {OUTPUT_FILE.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()