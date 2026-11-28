"""Memory relevance ranking and token-budget compact context formatting."""

from railpilot.memory.schemas import MemorySearchResult


def compute_relevance_score(
    match_score: float,
    importance_weight: float,
    is_structured: bool = False,
    recency_boost: float = 1.0,
) -> float:
    """Calculate composite relevance ranking score (0.0 to 2.0).

    Weights:
    - Structured exact key match gives baseline boost (1.0).
    - Semantic similarity provides continuous scale (0.0 to 1.0).
    - Importance weight applies multiplier (0.3 to 1.0).
    - Recency boost rewards recently updated/used preferences (up to 1.2).
    """
    base = 1.0 if is_structured else max(0.0, min(1.0, match_score))
    return round((base * 0.6 + importance_weight * 0.3) * recency_boost, 4)


def rank_memories(results: list[MemorySearchResult]) -> list[MemorySearchResult]:
    """Sort memory search results by composite relevance score descending."""
    return sorted(results, key=lambda r: r.relevance_score, reverse=True)


def build_compact_context(
    results: list[MemorySearchResult],
    max_chars: int = 1200,
    max_items: int = 5,
) -> str:
    """Format token-efficient, compact user preferences context.

    Enforces strict token/character budget and excludes internal IDs,
    raw timestamps, embeddings, and metadata.
    """
    if not results:
        return ""

    # 1. Sort by ranking
    ranked = rank_memories(results)

    # 2. Deduplicate by key (preserve highest score)
    seen_keys: set[str] = set()
    deduped: list[MemorySearchResult] = []
    for item in ranked:
        k = item.memory.key.lower() if item.memory.key else ""
        if k and k not in seen_keys:
            seen_keys.add(k)
            deduped.append(item)
        elif not k:
            deduped.append(item)

    # 3. Limit to max_items
    selected = deduped[:max_items]
    if not selected:
        return ""

    # 4. Build concise bulleted lines
    header = "User Travel Preferences:"
    lines = [header]

    for item in selected:
        mem = item.memory
        clean_key = (mem.key or "preference").replace("_", " ").strip()
        clean_val = mem.value.strip()
        line = f"- {clean_key}: {clean_val}"
        lines.append(line)

    full_text = "\n".join(lines)

    # 5. Enforce character budget
    if len(full_text) <= max_chars:
        return full_text

    # Truncate line by line to fit strictly within max_chars
    truncated_lines = [header]
    current_len = len(header)

    for line in lines[1:]:
        added_len = len(line) + 1  # newline
        if current_len + added_len > max_chars:
            break
        truncated_lines.append(line)
        current_len += added_len

    return "\n".join(truncated_lines)
