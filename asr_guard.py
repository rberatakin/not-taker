"""Bounded, local ASR quality checks. A suspicious passage is never a decision."""
import math
import re

PREFIX = "Ses kontrolü gerekli · "
SAMPLE_RATE = 16000


def _tokens(text):
    return re.findall(r"[^\W_]+", text.casefold().replace("\u0307", ""))


def suspicious(segments):
    """Indices contributing to contiguous runs, including across segment edges.

    Leave ordinary emphasis alone. Do not bridge long silences. This flags
    patterns, not the speaker's intent or a particular name in a glossary.
    """
    words, owners, flagged = [], [], set()
    previous_end = None
    for i, segment in enumerate(segments):
        if previous_end is not None and segment.start - previous_end > 1.5:
            words.clear()
            owners.clear()
        previous_end = segment.end
        for word in _tokens(segment.text):
            words.append(word)
            owners.append(i)
            # Eight identical words, five pairs, or four longer copies.
            for size in range(1, 13):
                count = 8 if size == 1 else 5 if size == 2 else 4
                length = size * count
                if length <= len(words) and words[-length:] == words[-size:] * count:
                    flagged.update(owners[-length:])
            if len(words) > 96:
                del words[:-48]
                del owners[:-48]
    return flagged


def _retry(model, samples, language, start, stop):
    """A single independent pass, with no glossary or prior-text conditioning."""
    clip = samples[round(start*SAMPLE_RATE):round(stop*SAMPLE_RATE)]
    if len(clip) < SAMPLE_RATE//4 or not clip.any():
        return []
    options = dict(language=language, beam_size=5, temperature=0.0,
                   task="transcribe", hotwords=None, condition_on_previous_text=False,
                   vad_filter=True)
    if language == "auto":
        options.update(language=None, multilingual=True)
    try:
        parts, _ = model.transcribe(clip, **options)
        parts = [s for s in parts if s.text.strip()]
        if not parts or suspicious(parts):
            return []
        rows = []
        for seg in parts:
            if not (0 <= seg.start < seg.end and seg.start < stop-start
                    and math.isfinite(seg.avg_logprob) and seg.avg_logprob >= -1.0
                    and seg.no_speech_prob <= .6 and seg.compression_ratio <= 2.4):
                return []
            rows.append((start + seg.start, PREFIX + "Yeniden çözümlendi · " + seg.text.strip()))
        return rows
    except (RuntimeError, OSError, ValueError, TypeError, IndexError, OverflowError):
        # No transcript or path in logs. Keep a visible marker on a failed retry.
        return []


def checked_rows(segments, samples, language, retry, on_retry):
    """Keep unaffected rows untouched. At most one retry per suspicious span."""
    segments = list(segments)
    bad = suspicious(segments)
    duration = len(samples) / SAMPLE_RATE
    i = 0
    while i < len(segments):
        row = segments[i]
        if i not in bad:
            yield row.start, row.text
            i += 1
            continue
        j = i + 1
        while j in bad and segments[j].start - segments[j-1].end <= 1.5:
            j += 1
        start = min(duration, max(0., row.start))
        limit = min(duration, segments[j].start) if j < len(segments) else duration
        end = min(limit, segments[j-1].end) if j < len(segments) else duration
        on_retry(start)
        recovered = _retry(retry, samples, language, start, end) if end > start else []
        if recovered:
            yield from recovered
        else:
            yield start, PREFIX + "Tekrar algılandı. Bu bölüm güvenilir biçimde çözümlenemedi."
        i = j
