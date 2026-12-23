"""Hash table with separate chaining: finds a record by its ID."""


class HashTable:
    def __init__(self, capacity=64):
        self.buckets = [[] for _ in range(capacity)]
        self.count = 0

    def bucket_for(self, key):
        """Simple polynomial hash, same idea as in C++."""
        total = 0
        for letter in key:
            total = (total * 31 + ord(letter)) % len(self.buckets)
        return self.buckets[total]

    def put(self, key, value):
        bucket = self.bucket_for(key)
        for pair in bucket:
            if pair[0] == key:
                pair[1] = value
                return
        bucket.append([key, value])
        self.count += 1
        if self.count > len(self.buckets) * 2:
            self.grow()

    def get(self, key):
        for pair in self.bucket_for(key):
            if pair[0] == key:
                return pair[1]
        return None

    def remove(self, key):
        bucket = self.bucket_for(key)
        for position in range(len(bucket)):
            if bucket[position][0] == key:
                bucket.pop(position)
                self.count -= 1
                return True
        return False

    def grow(self):
        """Double the buckets so chains stay short."""
        old_buckets = self.buckets
        self.buckets = [[] for _ in range(len(old_buckets) * 2)]
        for bucket in old_buckets:
            for key, value in bucket:
                self.bucket_for(key).append([key, value])

    def longest_chain(self):
        longest = 0
        for bucket in self.buckets:
            longest = max(longest, len(bucket))
        return longest
