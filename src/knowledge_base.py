"""The knowledge base. Every add/edit/delete updates ALL structures together.

  records     -> HashTable (ID -> record)
  by_question -> BST (question text -> ID), sorted listing and duplicate check
  trie        -> Trie (word -> IDs), autocomplete
  word_index  -> HashTable (word -> set of IDs), search
  answer_index-> HashTable (word -> set of IDs), words found only in answers
"""

from src.storage import load_json, save_json
from src.structures.bst import BST
from src.structures.hash_table import HashTable
from src.structures.trie import Trie
from src.text_utils import meaningful_words


class KnowledgeBase:
    def __init__(self, path, settings):
        self.path = path
        self.settings = settings
        self.records = HashTable()
        self.by_question = BST()
        self.trie = Trie()
        self.word_index = HashTable()
        self.answer_index = HashTable()
        self.highest_number = 0
        for record in load_json(path, []):
            self.index(record)

    # ---------- keeping the structures in step ----------

    def question_key(self, question):
        return " ".join(question.lower().split()).rstrip("?. ")

    def words_of(self, record):
        text = record["question"] + " " + record["topic"] + " " + " ".join(record["keywords"])
        return meaningful_words(text, self.settings)

    def answer_words_of(self, record):
        return meaningful_words(record["answer"], self.settings)

    def index(self, record):
        """Put one record into every structure."""
        record_id = record["id"]
        self.records.put(record_id, record)
        self.by_question.insert(self.question_key(record["question"]), record_id)
        for word in self.words_of(record):
            self.trie.insert(word, record_id)
            ids = self.word_index.get(word)
            if ids is None:
                ids = set()
                self.word_index.put(word, ids)
            ids.add(record_id)
        for word in self.answer_words_of(record):
            ids = self.answer_index.get(word)
            if ids is None:
                ids = set()
                self.answer_index.put(word, ids)
            ids.add(record_id)
        self.highest_number = max(self.highest_number, int(record_id[2:]))

    def unindex(self, record):
        """Take one record out of every structure."""
        record_id = record["id"]
        self.records.remove(record_id)
        self.by_question.delete(self.question_key(record["question"]))
        for word in self.words_of(record):
            self.trie.remove(word, record_id)
            ids = self.word_index.get(word)
            if ids is not None:
                ids.discard(record_id)
                if not ids:
                    self.word_index.remove(word)
        for word in self.answer_words_of(record):
            ids = self.answer_index.get(word)
            if ids is not None:
                ids.discard(record_id)
                if not ids:
                    self.answer_index.remove(word)

    # ---------- public operations ----------

    def get(self, record_id):
        return self.records.get(record_id)

    def all_records(self):
        """All records, in ID order."""
        result = [self.get(record_id) for _, record_id in self.by_question.in_order()]
        return sorted(result, key=lambda record: int(record["id"][2:]))

    def save(self):
        save_json(self.path, self.all_records())

    def check_duplicate(self, question, own_id=None):
        found = self.by_question.search(self.question_key(question))
        if found is not None and found != own_id:
            raise ValueError("This question already exists as " + found)

    def add(self, fields):
        self.check_duplicate(fields["question"])
        record = dict(fields)
        record["id"] = "KB%03d" % (self.highest_number + 1)
        self.index(record)
        self.save()
        return record

    def update(self, record_id, fields):
        old = self.get(record_id)
        if old is None:
            raise KeyError(record_id)
        self.check_duplicate(fields["question"], record_id)
        new = dict(fields)
        new["id"] = record_id
        self.unindex(old)
        self.index(new)
        self.save()
        return old

    def delete(self, record_id):
        old = self.get(record_id)
        if old is None:
            raise KeyError(record_id)
        self.unindex(old)
        self.save()
        return old

    def restore(self, record):
        """Put a deleted record back (used by Undo)."""
        self.check_duplicate(record["question"])
        self.index(record)
        self.save()
