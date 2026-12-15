# Group 3 
# Micarandayo, Sybil
# Jaca, Mary Gwyneth Grace
# Travero, Princess Dianne
# Arroyo, Natasha Christine
# Catacutan, Rhea Grace
# Mahusay, Diane

# --- HASH TABLE CONSTANTS ---
INITIAL_CAPACITY = 31       # prime starting size
MAX_LOAD_FACTOR = 0.7       # resize when the load factor goes above this


# --- PRIME-NUMBER HELPERS ---
def is_prime(number):
    if number < 2:
        return False

    if number % 2 == 0:
        return number == 2

    divisor = 3

    while divisor * divisor <= number:
        if number % divisor == 0:
            return False
        divisor += 2

    return True


# Smallest prime that is greater than or equal to the number
def next_prime(number):
    candidate = max(2, number)

    while not is_prime(candidate):
        candidate += 1

    return candidate


# --- CUSTOM HASH TABLE (SEPARATE CHAINING) ---
class HashTable:
    # Each bucket is a list of (key, value) pairs
    def __init__(self, capacity=INITIAL_CAPACITY):
        self.capacity = next_prime(capacity)
        self.buckets = [[] for _ in range(self.capacity)]
        self.size = 0

    # CUSTOM HASH FUNCTION
    # Supports strings (djb2) and integers (multiplicative hash)
    def _hash_code(self, key):
        # bool is an int in Python, reject it to avoid surprises
        if isinstance(key, bool):
            raise TypeError("Keys must be strings or integers.")

        if isinstance(key, int):
            code = (key * 2654435761) & 0xFFFFFFFF

        elif isinstance(key, str):
            code = 5381

            for character in key:
                code = (code * 33 + ord(character)) & 0xFFFFFFFF

        else:
            raise TypeError("Keys must be strings or integers.")

        # Mix the high bits into the low bits for a better spread
        return code ^ (code >> 16)

    # Bucket index of a key for the current capacity
    def _hash(self, key):
        return self._hash_code(key) % self.capacity

    # Find the position of a key inside its bucket, -1 if missing
    def _find_in_bucket(self, bucket, key):
        for position, (stored_key, _) in enumerate(bucket):
            if stored_key == key:
                return position

        return -1

    # Grow to the next prime and move every pair to its new bucket
    def _resize(self):
        old_buckets = self.buckets

        self.capacity = next_prime(self.capacity * 2)
        self.buckets = [[] for _ in range(self.capacity)]

        for bucket in old_buckets:
            for key, value in bucket:
                self.buckets[self._hash(key)].append((key, value))

    # INSERT / UPDATE
    def insert(self, key, value):
        bucket = self.buckets[self._hash(key)]
        position = self._find_in_bucket(bucket, key)

        # Key already exists, update its value
        if position != -1:
            bucket[position] = (key, value)
            return

        bucket.append((key, value))
        self.size += 1

        if self.load_factor() > MAX_LOAD_FACTOR:
            self._resize()

    # GET
    def get(self, key, default=None):
        bucket = self.buckets[self._hash(key)]
        position = self._find_in_bucket(bucket, key)

        if position == -1:
            return default

        return bucket[position][1]

    # DELETE
    def delete(self, key):
        bucket = self.buckets[self._hash(key)]
        position = self._find_in_bucket(bucket, key)

        if position == -1:
            raise KeyError(key)

        del bucket[position]
        self.size -= 1

    # CONTAINS
    def contains(self, key):
        bucket = self.buckets[self._hash(key)]
        return self._find_in_bucket(bucket, key) != -1

    # ITERATION
    def items(self):
        return [pair for bucket in self.buckets for pair in bucket]

    def keys(self):
        return [key for key, _ in self.items()]

    def values(self):
        return [value for _, value in self.items()]

    # PERFORMANCE INFORMATION
    def load_factor(self):
        return self.size / self.capacity

    # Pairs that share a bucket with another pair
    def count_collisions(self):
        return sum(len(b) - 1 for b in self.buckets if len(b) > 1)

    def max_bucket_length(self):
        return max((len(b) for b in self.buckets), default=0)

    # Returns a list where index n = number of buckets holding n pairs
    def bucket_distribution(self):
        distribution = [0] * (self.max_bucket_length() + 1)

        for bucket in self.buckets:
            distribution[len(bucket)] += 1

        return distribution

    def get_stats(self):
        return {
            "size": self.size,
            "capacity": self.capacity,
            "load_factor": self.load_factor(),
            "collisions": self.count_collisions(),
            "max_bucket_length": self.max_bucket_length(),
        }

    # DUNDER METHODS
    def __setitem__(self, key, value):
        self.insert(key, value)

    def __getitem__(self, key):
        bucket = self.buckets[self._hash(key)]
        position = self._find_in_bucket(bucket, key)

        if position == -1:
            raise KeyError(key)

        return bucket[position][1]

    def __delitem__(self, key):
        self.delete(key)

    def __contains__(self, key):
        return self.contains(key)

    def __len__(self):
        return self.size

    def __iter__(self):
        return iter(self.keys())

    def __repr__(self):
        return f"HashTable(size={self.size}, capacity={self.capacity})"


# --- CAMPUS HASH INDEX ---
# Keys are normalized so callers do not need to worry about case:
#   abbreviation -> uppercase    full name -> lowercase
#   node ID      -> integer      edge ID   -> uppercase
class CampusHashIndex:
    def __init__(self, graph):
        self.node_by_abbreviation = HashTable()
        self.node_by_name = HashTable()
        self.node_by_id = HashTable()
        self.edge_by_id = HashTable()

        for node in graph.get_all_nodes():
            self._index_node(node)

        for edge in graph.get_all_edges():
            self.edge_by_id.insert(str(edge.id).strip().upper(), edge)

    # Add one node to the three node tables
    def _index_node(self, node):
        self.node_by_abbreviation.insert(
            str(node.abbreviation).strip().upper(), node
        )
        self.node_by_name.insert(
            str(node.name).strip().lower(), node
        )
        self.node_by_id.insert(node.id, node)

    # LOOKUPS (O(1) average)
    # Accepts an integer ID, an abbreviation, or a full name
    def find_node(self, query):
        if isinstance(query, bool):
            return None

        if isinstance(query, int):
            return self.node_by_id.get(query)

        if not isinstance(query, str):
            return None

        text = query.strip()

        # Abbreviation first, then full name
        node = self.node_by_abbreviation.get(text.upper())

        if node is None:
            node = self.node_by_name.get(text.lower())

        return node

    def find_edge(self, edge_id):
        if not isinstance(edge_id, str):
            return None

        return self.edge_by_id.get(edge_id.strip().upper())

    # SEARCH
    # Exact match through the hash table first (O(1)), then partial
    # case-insensitive matching on names and abbreviations (O(n))
    def search_nodes(self, keyword):
        exact = self.find_node(keyword)

        if exact is not None:
            return [exact]

        if not isinstance(keyword, str) or not keyword.strip():
            return []

        text = keyword.strip().lower()
        matches = []

        for node in self.node_by_id.values():
            if (text in str(node.name).lower()
                    or text in str(node.abbreviation).lower()):
                matches.append(node)

        matches.sort(key=lambda node: node.id)

        return matches

    # REMOVAL (keeps all node tables in sync)
    def remove_node(self, query):
        node = self.find_node(query)

        if node is None:
            raise KeyError(query)

        self.node_by_abbreviation.delete(
            str(node.abbreviation).strip().upper()
        )
        self.node_by_name.delete(str(node.name).strip().lower())
        self.node_by_id.delete(node.id)

        return node

    def remove_edge(self, edge_id):
        edge = self.find_edge(edge_id)

        if edge is None:
            raise KeyError(edge_id)

        self.edge_by_id.delete(str(edge.id).strip().upper())

        return edge

    # DISPLAY STATS
    def print_stats(self):
        tables = [
            ("NODES BY ABBREVIATION", self.node_by_abbreviation),
            ("NODES BY FULL NAME", self.node_by_name),
            ("NODES BY ID", self.node_by_id),
            ("EDGES BY EDGE ID", self.edge_by_id),
        ]

        print("\n===== HASH TABLE STATISTICS =====")

        print(
            f"{'TABLE':<24}"
            f"{'SIZE':>6}"
            f"{'CAPACITY':>10}"
            f"{'LOAD':>8}"
            f"{'COLLISIONS':>12}"
            f"{'MAX BUCKET':>12}"
        )

        for title, table in tables:
            stats = table.get_stats()

            print(
                f"{title:<24}"
                f"{stats['size']:>6}"
                f"{stats['capacity']:>10}"
                f"{stats['load_factor']:>8.2f}"
                f"{stats['collisions']:>12}"
                f"{stats['max_bucket_length']:>12}"
            )

        print("\n===== BUCKET DISTRIBUTION =====")

        for title, table in tables:
            print(f"\n{title}")
            print(f"{'PAIRS IN BUCKET':<18}{'BUCKETS':>10}")

            for length, count in enumerate(table.bucket_distribution()):
                print(f"{length:<18}{count:>10}")


# BUILD THE INDEX FROM A GRAPH (main function for app.py / UI)
def build_campus_index(graph):
    return CampusHashIndex(graph)

