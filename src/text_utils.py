"""Small helpers for turning a sentence into normalized search words."""

import re


def split_words(text):
    """Lowercase words and numbers only (preserving hyphenated tokens)."""
    return re.findall(r"\d+\.\d+|[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())


def stem_word(word):
    """Apply lightweight, conservative English suffix stripping."""
    if len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("ing") and len(word) > 5:
        base = word[:-3]
        if len(base) >= 3 and base[-1] == base[-2]:
            base = base[:-1]
        return base
    if word.endswith("ed") and len(word) > 4:
        base = word[:-2]
        if len(base) >= 3 and base[-1] == base[-2]:
            base = base[:-1]
        return base
    if word.endswith("es") and len(word) > 4 and word[-3] in "sxzho":
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and not word.endswith("us"):
        return word[:-1]
    return word


def normalize(word, synonyms):
    """Apply synonyms before and after lightweight suffix normalization."""
    word = synonyms.get(word, word)
    stemmed = stem_word(word)
    return synonyms.get(stemmed, stemmed)


def meaningful_words(text, settings):
    """Words that matter for searching (stop words removed, no repeats)."""
    stop_words = set(settings["stop_words"])
    synonyms = settings["synonyms"]
    result = []
    text = " ".join(split_words(text))
    for phrase, joined in settings.get("phrases", {}).items():
        text = re.sub(r"\b%s\b" % phrase, joined, text)
    for word in split_words(text):
        if word in stop_words or "." in word:   # "1.8" is a value, not a topic
            continue
        word = normalize(word, synonyms)
        if word in stop_words:
            continue
        if word not in result:
            result.append(word)
    return result
