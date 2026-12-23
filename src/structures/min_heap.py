"""Min-heap: the smallest priority number comes out first (triage)."""


class MinHeap:
    def __init__(self):
        self.items = []  # each entry is (priority, order, data)
        self.order = 0   # breaks ties: older entries first

    def push(self, priority, data):
        self.items.append((priority, self.order, data))
        self.order += 1
        self.move_up(len(self.items) - 1)

    def pop(self):
        if not self.items:
            return None
        top = self.items[0]
        last = self.items.pop()
        if self.items:
            self.items[0] = last
            self.move_down(0)
        return top[2]

    def move_up(self, index):
        while index > 0:
            parent = (index - 1) // 2
            if self.items[index][:2] >= self.items[parent][:2]:
                return
            self.items[index], self.items[parent] = self.items[parent], self.items[index]
            index = parent

    def move_down(self, index):
        size = len(self.items)
        while True:
            smallest = index
            for child in (2 * index + 1, 2 * index + 2):
                if child < size and self.items[child][:2] < self.items[smallest][:2]:
                    smallest = child
            if smallest == index:
                return
            self.items[index], self.items[smallest] = self.items[smallest], self.items[index]
            index = smallest

    def size(self):
        return len(self.items)

    def sorted_view(self):
        """List items in priority order without changing the heap."""
        copy = MinHeap()
        copy.items = list(self.items)
        result = []
        while copy.items:
            priority = copy.items[0][0]
            result.append((priority, copy.pop()))
        return result
