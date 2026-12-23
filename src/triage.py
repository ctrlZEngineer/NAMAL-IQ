"""Unanswered questions: a FIFO queue (arrival order) + min-heap (priority).

The queue is the real list. The heap is rebuilt from it after every change,
so the two can never disagree.
"""

from datetime import datetime

from src.storage import load_json, save_json
from src.structures.fifo_queue import Queue
from src.structures.min_heap import MinHeap
from src.text_utils import meaningful_words, split_words

MAXIMUM_PENDING = 100


class Triage:
    def __init__(self, path, settings):
        self.path = path
        self.settings = settings
        self.queue = Queue()
        self.queue.load(load_json(path, []))
        self.heap = MinHeap()
        self.rebuild_heap()

    def priority_of(self, item):
        """1 = urgent, 2 = important, 3 = normal. Repeated asks move up."""
        priority = 3
        for word in split_words(item["question"]):
            priority = min(priority, self.settings["urgent_words"].get(word, 3))
        if item["times_asked"] >= 3:
            priority = max(1, priority - 1)
        return priority

    def rebuild_heap(self):
        self.heap = MinHeap()
        for item in self.queue.to_list():
            self.heap.push(self.priority_of(item), item)

    def changed(self):
        self.rebuild_heap()
        save_json(self.path, self.queue.to_list())

    def add(self, question):
        """Queue a question. The same question is counted, not duplicated."""
        words = set(meaningful_words(question, self.settings))
        if not words:
            return None
        items = self.queue.to_list()
        for item in items:
            if set(meaningful_words(item["question"], self.settings)) == words:
                item["times_asked"] += 1
                self.changed()
                return item
        if len(items) >= MAXIMUM_PENDING:
            return None
        number = max([item["id"] for item in items], default=0) + 1
        item = {
            "id": number,
            "question": question,
            "times_asked": 1,
            "asked_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
        self.queue.enqueue(item)
        self.changed()
        return item

    def remove(self, item_id):
        item = self.queue.remove(item_id)
        if item is not None:
            self.changed()
        return item

    def restore(self, item):
        """Put an item back in its original arrival position (Undo)."""
        items = self.queue.to_list()
        used = [other["id"] for other in items]
        if item["id"] in used:
            item["id"] = max(used) + 1
        items.append(item)
        items.sort(key=lambda other: (other["asked_at"], other["id"]))
        self.queue.load(items)
        self.changed()

    def by_priority(self):
        return [dict(item, priority=p) for p, item in self.heap.sorted_view()]
