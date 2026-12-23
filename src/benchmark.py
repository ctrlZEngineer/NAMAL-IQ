"""Timing tests on temporary data. The real knowledge base is not touched."""

import random
import time

from src.structures.bst import BST
from src.structures.fifo_queue import Queue
from src.structures.graph import Graph
from src.structures.hash_table import HashTable
from src.structures.linked_list import LinkedList
from src.structures.min_heap import MinHeap
from src.structures.stack import Stack
from src.structures.trie import Trie

SIZES = [100, 1000, 5000]


def milliseconds(work):
    """Run a function once and return how long it took."""
    start = time.perf_counter()
    work()
    return round((time.perf_counter() - start) * 1000, 3)


def run_one_size(size):
    keys = ["key%05d" % number for number in range(size)]
    random.Random(7).shuffle(keys)  # fixed seed; shuffled keeps the BST bushy

    table, tree, trie = HashTable(), BST(), Trie()
    stack, queue, heap, graph = Stack(), Queue(), MinHeap(), Graph()
    chain = LinkedList(limit=size)
    results = {}

    def time_it(name, work):
        results[name] = milliseconds(work)

    time_it("Linked List: append all", lambda: [chain.append(k) for k in keys])
    time_it("Linked List: traverse", chain.to_list)
    time_it("Stack: push + pop all", lambda: ([stack.push(k) for k in keys], [stack.pop() for k in keys]))
    time_it("Queue: enqueue + dequeue all", lambda: ([queue.enqueue(k) for k in keys], [queue.dequeue() for k in keys]))
    time_it("Hash Table: insert all", lambda: [table.put(k, 1) for k in keys])
    time_it("Hash Table: find all", lambda: [table.get(k) for k in keys])
    time_it("BST: insert all", lambda: [tree.insert(k, 1) for k in keys])
    time_it("BST: find all", lambda: [tree.search(k) for k in keys])
    time_it("Trie: insert all", lambda: [trie.insert(k, k) for k in keys])
    time_it("Trie: 100 prefix searches", lambda: [trie.starts_with("key0") for _ in range(100)])
    time_it("Min-Heap: push + pop all", lambda: ([heap.push(k, k) for k in keys], [heap.pop() for _ in keys]))
    for number in range(1, size):
        graph.add_edge(number - 1, number)
    time_it("Graph: BFS end to end", lambda: graph.shortest_path(0, size - 1))
    time_it("Plain list: find all (compare)", lambda: [k in keys for k in keys])
    return results


def run_benchmarks():
    all_results = {size: run_one_size(size) for size in SIZES}
    rows = []
    for name in all_results[SIZES[0]]:
        rows.append({"operation": name, "times": [all_results[s][name] for s in SIZES]})
    return {"sizes": SIZES, "rows": rows}
