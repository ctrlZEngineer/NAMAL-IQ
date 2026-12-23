"""Answer a question by scoring records that share words with it.

Combines:
- Inverse-frequency word weights (rare terms score higher)
- Lightweight fuzzy matching for minor student typos
- Exact-question similarity & keyword-match tie-breaking
- Conversational follow-up word carry-over from the Linked List history
- Min-Heap top-k ranking
"""

from difflib import get_close_matches

from src.structures.min_heap import MinHeap
from src.text_utils import meaningful_words, split_words

MINIMUM_SCORE = 0.55   # minimum weighted share of query words matched
FUZZY_WEIGHT = 0.85    # small penalty when matched via typo tolerance
FUZZY_CUTOFF = 0.80    # similarity threshold for close word matches
ANSWER_WEIGHT = 0.7    # a word found only in the answer is weaker evidence


def word_weight(kb, word):
    """Rare words are worth more than common words."""
    ids = kb.word_index.get(word)
    if ids is None:
        return 1.0
    return 1.0 / (1 + 0.12 * (len(ids) - 1))


def index_vocabulary(kb):
    """Collect all indexed words from the hash-table buckets."""
    words = []
    for bucket in kb.word_index.buckets:
        for word, _ in bucket:
            words.append(word)
    return words


def resolve_words(kb, words):
    """Map each query word to (resolved_word, confidence)."""
    vocab = None
    resolved = []
    seen = set()
    for word in words:
        if kb.word_index.get(word) is not None or kb.answer_index.get(word) is not None:
            if word not in seen:
                resolved.append((word, 1.0))
                seen.add(word)
            continue
        # Only attempt fuzzy typo recovery on words long enough to be meaningful.
        if len(word) >= 4:
            if vocab is None:
                vocab = index_vocabulary(kb)
            matches = get_close_matches(word, vocab, n=1, cutoff=FUZZY_CUTOFF)
            if matches:
                hit = matches[0]
                if hit not in seen:
                    resolved.append((hit, FUZZY_WEIGHT))
                    seen.add(hit)
                continue
        if word not in seen:
            resolved.append((word, 1.0))
            seen.add(word)
    return resolved


def rank(kb, words, required=()):
    """Return a list of (score, record), best first."""
    if not words:
        return []

    resolved = resolve_words(kb, words)
    query_words = [w for w, _ in resolved]
    query_set = set(query_words)

    candidates = set()
    for word in query_words:
        candidates.update(kb.word_index.get(word) or set())
        candidates.update(kb.answer_index.get(word) or set())

    if not candidates:
        return []

    optional = set(kb.settings["optional_words"])
    heap = MinHeap()
    for record_id in sorted(candidates):
        record = kb.get(record_id)
        record_words = set(kb.words_of(record))
        answer_words = set(kb.answer_words_of(record))
        if not (record_words | answer_words).issuperset(required):
            continue

        matched = total = 0.0
        topic_hit = False
        for word, conf in resolved:
            strength = 1.0 if word in record_words else ANSWER_WEIGHT if word in answer_words else 0.0
            if word in optional and not strength:
                continue   # "is X offered/available?" is really about X
            weight = word_weight(kb, word)
            total += weight
            matched += weight * conf * strength
            topic_hit = topic_hit or (strength > 0 and word not in optional)
        # "offered" or "available" alone says nothing about the subject.
        if not total or (not topic_hit and not query_set <= optional):
            continue
        score = matched / total

        # Tie-breakers: closeness to the record's own question and keyword overlap.
        question_words = set(meaningful_words(record["question"], kb.settings))
        shared_q = len(query_set & question_words)
        closeness = shared_q / max(1, len(query_set | question_words))

        kw_words = set(meaningful_words(" ".join(record["keywords"]), kb.settings))
        kw_hit = len(query_set & kw_words) / max(1, len(query_set))

        combined_rank = score + 0.35 * closeness + 0.15 * kw_hit
        heap.push(-combined_rank, (score, record))

    results = []
    while heap.size() > 0 and len(results) < 5:
        results.append(heap.pop())
    return results


def find_answer(kb, question, previous_turn, concepts):
    """Return (record or None, related records, used_context)."""
    words = meaningful_words(concepts.join_phrases(question), kb.settings)
    words, required, missing = concepts.resolve(words, kb.word_index)
    # Fast exact-key check using the BST for instant exact hits.
    exact_id = kb.by_question.search(kb.question_key(question))
    if exact_id is not None:
        exact_record = kb.get(exact_id)
        others = [r for _, r in rank(kb, words) if r["id"] != exact_id]
        return exact_record, others[:3], False

    # The question is about something no record covers: do not guess.
    if missing is not None:
        return None, [], False

    # A one-word question like "fee kitni hai" gets the general answer.
    if len(words) == 1 and not set(split_words(question)) & set(kb.settings["follow_up_words"]):
        general = kb.get(concepts.data["defaults"].get(words[0], ""))
        if general is not None:
            return general, [r for _, r in rank(kb, words) if r["id"] != general["id"]][:3], False

    results = rank(kb, words, required)
    used_context = False

    # A follow-up like "what is its fee?" borrows words from the last turn.
    follow_ups = set(kb.settings["follow_up_words"])
    is_follow_up = any(word in follow_ups for word in split_words(question))
    if previous_turn is not None and is_follow_up:
        own = [w for w in words if w not in follow_ups]
        all_known = bool(own) and all(kb.word_index.get(w) is not None for w in own)
        # Borrow context ONLY when it is a short follow-up with genuine pronouns
        # (e.g. "what is its fee?") and contains NO unknown out-of-scope words.
        if all_known and len(own) <= 2:
            extra = [w for w in previous_turn["words"] if w not in words]
            combined = rank(kb, own + extra[:2], required)
            if combined and combined[0][0] >= MINIMUM_SCORE and (not results or results[0][0] < 0.99):
                results = combined
                used_context = True

    if not results or results[0][0] < MINIMUM_SCORE:
        related = [record for _, record in results[:3]]
        return None, related, used_context

    related = [record for score, record in results[1:] if score >= 0.25]
    return results[0][1], related[:3], used_context


def suggest(kb, text, limit=8):
    """Autocomplete: questions containing a word that starts with the typed prefix."""
    parts = split_words(text)
    if not parts or len(parts[-1]) < 2:
        return []
    prefix = parts[-1]
    earlier = set(meaningful_words(" ".join(parts[:-1]), kb.settings))

    scored = []
    seen = set()
    for _, ids in kb.trie.starts_with(prefix):
        for record_id in ids:
            if record_id in seen:
                continue
            seen.add(record_id)
            record = kb.get(record_id)
            q_words = set(meaningful_words(record["question"], kb.settings))
            overlap = len(earlier & q_words)
            scored.append((-overlap, record["question"]))

    scored.sort(key=lambda item: (item[0], item[1]))
    return [question for _, question in scored[:limit]]
