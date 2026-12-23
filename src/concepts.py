"""Understands what a question is about before searching (data/concepts.json)."""

import re

from src.structures.graph import ConceptGraph
from src.text_utils import split_words


class Concepts:
    def __init__(self, data):
        self.data = data
        self.graph = ConceptGraph()
        for parent, children in data["is_a"].items():
            for child in children:
                self.graph.add_is_a(child, parent)
        self.known = set(data["unverified"]) | set(self.graph.parents)
        self.known |= set(data["is_a"])

    def join_phrases(self, text):
        text = " ".join(split_words(text))
        for phrase, word in self.data["phrases"].items():
            text = re.sub(r"\b%s\b" % phrase, word, text)
        return text

    def small_talk(self, text):
        text = " ".join(split_words(text))
        for pattern, reply in self.data["small_talk"].items():
            if re.fullmatch(pattern, text):
                return reply
        return None

    def not_offered(self, text):
        """Name of an unlisted program mentioned in the question, or None."""
        text = " ".join(split_words(text))
        if not re.search(r"\b(bs|degree|program|offer|fee|admission|engineering|mbbs)\b", text):
            return None
        for name in self.data["not_offered"]["names"]:
            if re.search(r"\b%s\b" % name, text):
                return name
        return None

    def resolve(self, words, index):
        """Swap each concept word for the closest broader word the records use.

        Returns (words, required, missing). A record must contain every
        required word; missing is a concept that no record talks about.
        """
        result, required = [], []
        for word in words:
            if word in self.known:
                match = next((w for w in self.graph.broader(word) if index.get(w)), None)
                if match is None:
                    return words, [], word
                required.append(match)
                word = match
            if word not in result:
                result.append(word)
        # "girls hostel fee" is still a hostel fee question.
        core = [w for w in result if w not in self.data["qualifiers"]]
        return core or result, required, None

    def unverified_topic(self, word):
        """(subject, office key) for a concept without a verified answer."""
        for concept in self.graph.broader(word):
            if concept in self.data["unverified"]:
                return self.data["unverified"][concept]
        return None
