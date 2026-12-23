"""Undirected graph helper for BFS shortest-path queries."""

from collections import deque


class Graph:
    def __init__(self):
        self.neighbors = {}  # adjacency list

    def add_edge(self, a, b):
        self.neighbors.setdefault(a, [])
        self.neighbors.setdefault(b, [])
        if b not in self.neighbors[a]:
            self.neighbors[a].append(b)
            self.neighbors[b].append(a)

    def shortest_path(self, start, goal):
        """BFS: fewest steps from start to goal. Empty list if none."""
        if start not in self.neighbors or goal not in self.neighbors:
            return []
        came_from = {start: None}
        waiting = deque([start])
        while waiting:
            place = waiting.popleft()
            if place == goal:
                path = []
                while place is not None:
                    path.append(place)
                    place = came_from[place]
                return path[::-1]
            for next_place in self.neighbors[place]:
                if next_place not in came_from:
                    came_from[next_place] = place
                    waiting.append(next_place)
        return []


class ConceptGraph:
    """Directed "is a" graph, e.g. cat -> pet -> animal."""

    def __init__(self):
        self.parents = {}  # word -> list of broader words

    def add_is_a(self, child, parent):
        self.parents.setdefault(child, []).append(parent)

    def broader(self, word):
        """BFS upward: the word itself, then every broader concept, nearest first."""
        found = [word]
        waiting = deque([word])
        while waiting:
            for parent in self.parents.get(waiting.popleft(), []):
                if parent not in found:
                    found.append(parent)
                    waiting.append(parent)
        return found
