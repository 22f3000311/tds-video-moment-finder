import json
import re
from pathlib import Path
from collections import defaultdict

from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parent.parent
INDEX_FILE = ROOT / "data" / "transcript_index.json"
PLAYLIST_FILE = ROOT / "tds_playlist.json"


def tokenize(text):
    """Normalize text and remove common words that add little meaning."""
    stopwords = {
        "a", "an", "and", "are", "as", "at", "be", "by", "can",
        "could", "do", "does", "for", "from", "how", "i", "in",
        "into", "is", "it", "of", "on", "or", "the", "their",
        "this", "to", "using", "what", "when", "where", "which",
        "who", "why", "with", "would", "you", "your",
    }

    terms = re.findall(r"[a-z0-9]+", text.lower())
    return [term for term in terms if term not in stopwords]


class TranscriptSearch:
    def __init__(self):
        with INDEX_FILE.open(encoding="utf-8") as f:
            self.videos = json.load(f)

        # Load titles from the original playlist when available.
        self.titles = {}

        if PLAYLIST_FILE.exists():
            with PLAYLIST_FILE.open(encoding="utf-8") as f:
                playlist = json.load(f)

            self.titles = {
                video["id"]: video.get("title", "")
                for video in playlist.get("entries", [])
                if video.get("id")
            }

        self.documents = []
        self.metadata = []

        for video in self.videos:
            video_id = video["video_id"]
            title = self.titles.get(video_id, video.get("title", ""))

            for segment in video["segments"]:
                text = segment["text"]

                self.documents.append(text)
                self.metadata.append({
                    "video_id": video_id,
                    "title": title,
                    "t": segment["t"],
                    "text": text,
                })

        if not self.documents:
            raise ValueError("Transcript index contains no segments.")

        tokenized = [tokenize(doc) for doc in self.documents]
        self.bm25 = BM25Okapi(tokenized)

        print(
            f"Search ready: {len(self.videos)} videos, "
            f"{len(self.documents)} segments"
        )

    def search(self, query, limit=5):
        terms = tokenize(query)

        if not terms:
            return []

        scores = self.bm25.get_scores(terms)

        # Reward segments containing meaningful multi-word query phrases.
        query_text = " ".join(terms)
        query_phrases = [
            " ".join(terms[i:i + size])
            for size in (3, 2)
            for i in range(len(terms) - size + 1)
        ]

        ranked = []

        for i, base_score in enumerate(scores):
            item = self.metadata[i]
            text = item["text"].lower()
            normalized_text = " ".join(tokenize(text))

            if base_score <= 0:
                continue

            phrase_bonus = sum(
                2.0 if phrase in normalized_text else 0.0
                for phrase in query_phrases
            )

            # A modest bonus for the full query when it occurs in the text.
            full_query_bonus = 3.0 if query_text in normalized_text else 0.0

            final_score = float(base_score) + phrase_bonus + full_query_bonus
            ranked.append((i, final_score))

        ranked.sort(key=lambda pair: pair[1], reverse=True)

        results = []
        seen = set()

        for i, score in ranked:
            item = self.metadata[i]
            video_id = item["video_id"]

            # Prefer different videos in the returned results.
            if video_id in seen:
                continue

            seen.add(video_id)

            timestamp = int(item["t"])

            results.append({
                "video_id": video_id,
                "title": item["title"],
                "timestamp": timestamp,
                "text": item["text"],
                "score": round(score, 4),
                "url": (
                    f"https://www.youtube.com/watch?v={video_id}"
                    f"&t={timestamp}s"
                ),
            })

            if len(results) >= limit:
                break

        return results