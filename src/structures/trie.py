"""Trie: prefix autocomplete for question words and keywords."""


class TrieNode:
    def __init__(self):
        self.children = {}
        self.ids = set()  # records that contain the word ending here


class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word, record_id):
        current = self.root
        for letter in word:
            if letter not in current.children:
                current.children[letter] = TrieNode()
            current = current.children[letter]
        current.ids.add(record_id)

    def remove(self, word, record_id):
        """Remove one record from a word and prune empty branches."""
        path = []
        current = self.root
        for letter in word:
            if letter not in current.children:
                return
            path.append((current, letter))
            current = current.children[letter]
        current.ids.discard(record_id)
        while path and not current.ids and not current.children:
            parent, letter = path.pop()
            del parent.children[letter]
            current = parent

    def starts_with(self, prefix, limit=20):
        """Return up to `limit` (word, ids) pairs that begin with prefix."""
        current = self.root
        for letter in prefix:
            if letter not in current.children:
                return []
            current = current.children[letter]
        found = []
        waiting = [(current, prefix)]
        while waiting and len(found) < limit:
            node, word = waiting.pop()
            if node.ids:
                found.append((word, sorted(node.ids)))
            for letter in sorted(node.children, reverse=True):
                waiting.append((node.children[letter], word + letter))
        return found
