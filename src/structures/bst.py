"""Binary search tree keyed by text. Loops are used (no deep recursion)."""


class TreeNode:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.left = None
        self.right = None


class BST:
    def __init__(self):
        self.root = None
        self.size = 0

    def insert(self, key, value):
        if self.root is None:
            self.root = TreeNode(key, value)
            self.size = 1
            return
        current = self.root
        while True:
            if key == current.key:
                current.value = value
                return
            side = "left" if key < current.key else "right"
            child = getattr(current, side)
            if child is None:
                setattr(current, side, TreeNode(key, value))
                self.size += 1
                return
            current = child

    def search(self, key):
        current = self.root
        while current is not None:
            if key == current.key:
                return current.value
            current = current.left if key < current.key else current.right
        return None

    def delete(self, key):
        parent = None
        current = self.root
        while current is not None and current.key != key:
            parent = current
            current = current.left if key < current.key else current.right
        if current is None:
            return False

        # Two children: copy the in-order successor here, then remove it.
        if current.left is not None and current.right is not None:
            parent = current
            successor = current.right
            while successor.left is not None:
                parent = successor
                successor = successor.left
            current.key = successor.key
            current.value = successor.value
            current = successor

        # Now the node has at most one child.
        child = current.left if current.left is not None else current.right
        if parent is None:
            self.root = child
        elif parent.left is current:
            parent.left = child
        else:
            parent.right = child
        self.size -= 1
        return True

    def in_order(self):
        """Return (key, value) pairs in sorted key order."""
        result = []
        waiting = []
        current = self.root
        while waiting or current is not None:
            while current is not None:
                waiting.append(current)
                current = current.left
            current = waiting.pop()
            result.append((current.key, current.value))
            current = current.right
        return result

    def height(self):
        tallest = 0
        waiting = [(self.root, 1)]
        while waiting:
            node, level = waiting.pop()
            if node is not None:
                tallest = max(tallest, level)
                waiting.append((node.left, level + 1))
                waiting.append((node.right, level + 1))
        return tallest
