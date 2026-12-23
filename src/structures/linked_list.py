"""Singly linked list: remembers the conversation turns of one chat session."""


class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedList:
    def __init__(self, limit=10):
        self.head = None
        self.tail = None
        self.size = 0
        self.limit = limit  # keep only the newest turns

    def append(self, data):
        """Add a turn at the end. O(1)."""
        node = Node(data)
        if self.head is None:
            self.head = node
        else:
            self.tail.next = node
        self.tail = node
        self.size += 1
        if self.size > self.limit:
            self.remove_first()

    def remove_first(self):
        if self.head is None:
            return
        self.head = self.head.next
        self.size -= 1
        if self.head is None:
            self.tail = None

    def last(self):
        """Return the newest turn, or None."""
        if self.tail is None:
            return None
        return self.tail.data

    def to_list(self):
        items = []
        current = self.head
        while current is not None:
            items.append(current.data)
            current = current.next
        return items
