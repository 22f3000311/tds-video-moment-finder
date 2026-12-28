---
name: tds-video-moment-finder
description: Find relevant moments in IIT Madras TDS course videos using timestamped English transcripts.
---

# TDS Video Moment Finder

## Purpose

Find moments in official TDS course videos that answer a user's
question. Use the transcript search API rather than guessing timestamps
from video titles.

## Search procedure

1. Understand the user's question and identify the key topic.
2. Search the transcript API using the most informative terms.
3. If the first search is weak, try a shorter query or relevant synonyms.
4. Inspect the returned transcript text to determine whether it
   actually discusses the requested topic.
5. Select up to five relevant moments from distinct videos or
   sufficiently different portions of a video.
6. Use the supplied YouTube timestamp links.
7. Return valid JSON only.

## API

Base URL:
https://tds-video-moment-finder.onrender.com

Search endpoint:

GET https://tds-video-moment-finder.onrender.com/search?q=<URL-encoded-question>&limit=5

Use this API to search timestamped English transcripts from official TDS course videos.

The endpoint returns JSON containing:

- `question`: the search query
- `links`: YouTube video URLs with timestamps
- `results`: matching transcript segments, titles, and relevance scores

URL-encode the question parameter. Start with the user's question, then try shorter queries or relevant synonyms if the results are weak.

## Output format

Return an object with this structure:

{
  "question": "The user's original question",
  "links": [
    "https://www.youtube.com/watch?v=VIDEO_ID&t=123s"
  ]
}

Rules:

- The question field must contain the user's question.
- The links field must be an array of no more than five YouTube URLs.
- Links must include timestamps in seconds.
- Only return moments supported by the transcript results.
- Do not invent video IDs or timestamps.
- If no relevant moment is found, return an empty links array.
- Return valid JSON without Markdown fences or additional commentary.