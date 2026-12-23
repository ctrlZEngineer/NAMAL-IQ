"""FIFO queue made of linked nodes: unanswered student questions."""

from src.structures.linked_list import Node


class Queue:
    def __init__(self):
        self.front = None
        self.rear = None
        self.count = 0

    def enqueue(self, data):
        """Add at the rear. O(1)."""
        node = Node(data)
        if self.rear is None:
            self.front = node
        else:
            self.rear.next = node
        self.rear = node
        self.count += 1

    def dequeue(self):
        """Remove from the front. O(1)."""
        if self.front is None:
            return None
        data = self.front.data
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self.count -= 1
        return data

    def to_list(self):
        """Oldest first."""
        items = []
        current = self.front
        while current is not None:
            items.append(current.data)
            current = current.next
        return items

    def load(self, items):
        """Replace the whole queue with a list (oldest first)."""
        self.front = None
        self.rear = None
        self.count = 0
        for item in items:
            self.enqueue(item)

    def remove(self, item_id):
        """Remove one item by its "id", keeping the order of the others."""
        kept = []
        removed = None
        for item in self.to_list():
            if item["id"] == item_id:
                removed = item
            else:
                kept.append(item)
        self.load(kept)
        return removed
