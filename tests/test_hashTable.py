# Group 3 
# Micarandayo, Sybil
# Jaca, Mary Gwyneth Grace
# Travero, Princess Dianne
# Arroyo, Natasha Christine
# Catacutan, Rhea Grace
# Mahusay, Diane

# --- TEST IMPORTS ---
import unittest

from graph import Graph, Node, Edge
from hash_table import (
    HashTable,
    CampusHashIndex,
    build_campus_index,
    is_prime,
    next_prime
)


# --- BASIC HASH TABLE TEST CLASS ---
class TestHashTable(unittest.TestCase):

    # --- TEST SETUP ---
    def setUp(self):
        self.table = HashTable()

    # BASIC HASH TABLE OPERATIONS

    def test_insert_and_get(self):
        self.table.insert("CSM", "College of Science and Mathematics")

        self.assertEqual(
            self.table.get("CSM"),
            "College of Science and Mathematics"
        )

    def test_get_nonexistent_key(self):
        self.assertIsNone(self.table.get("UNKNOWN"))

    def test_get_with_default(self):
        self.assertEqual(
            self.table.get("UNKNOWN", "Not Found"),
            "Not Found"
        )

    def test_update_existing_key(self):
        self.table.insert("CSM", "Old Name")
        self.table.insert("CSM", "New Name")

        self.assertEqual(self.table.get("CSM"), "New Name")
        self.assertEqual(len(self.table), 1)

    def test_contains(self):
        self.table.insert("CSM", "College of Science and Mathematics")

        self.assertTrue(self.table.contains("CSM"))
        self.assertFalse(self.table.contains("ADMIN"))

    def test_delete(self):
        self.table.insert("CSM", "College of Science and Mathematics")
        self.table.delete("CSM")

        self.assertFalse(self.table.contains("CSM"))
        self.assertEqual(len(self.table), 0)

    def test_delete_nonexistent_key(self):
        with self.assertRaises(KeyError):
            self.table.delete("UNKNOWN")

    # COLLISION HANDLING

    def test_collision_handling(self):
        # Find two different keys that map to the same bucket.
        first_key = "CSM"
        first_bucket = self.table._hash(first_key)

        second_key = None

        for number in range(10000):
            candidate = f"NODE{number}"

            if (
                candidate != first_key
                and self.table._hash(candidate) == first_bucket
            ):
                second_key = candidate
                break

        self.assertIsNotNone(second_key)

        self.table.insert(first_key, "College of Science and Mathematics")
        self.table.insert(second_key, "Another Building")

        self.assertEqual(
            self.table.get(first_key),
            "College of Science and Mathematics"
        )
        self.assertEqual(
            self.table.get(second_key),
            "Another Building"
        )

        self.assertGreaterEqual(self.table.count_collisions(), 1)

    # RESIZING

    def test_resize(self):
        small_table = HashTable(capacity=3)
        original_capacity = small_table.capacity

        small_table.insert("A", 100)
        small_table.insert("B", 200)
        small_table.insert("C", 300)

        self.assertGreater(small_table.capacity, original_capacity)

        # Check whether values remain after resizing.
        self.assertEqual(small_table.get("A"), 100)
        self.assertEqual(small_table.get("B"), 200)
        self.assertEqual(small_table.get("C"), 300)

    # INTEGER AND STRING KEYS

    def test_integer_keys(self):
        self.table.insert(123, "Campus Building")

        self.assertEqual(self.table.get(123), "Campus Building")

    def test_invalid_key_type(self):
        with self.assertRaises(TypeError):
            self.table.insert(3.14, "Invalid Key")

    def test_boolean_key_rejected(self):
        with self.assertRaises(TypeError):
            self.table.insert(True, "Invalid Key")

    # HASH TABLE INFORMATION

    def test_load_factor(self):
        self.table.insert("CSM", "Building")
        self.table.insert("ADMIN", "Building")

        expected = 2 / self.table.capacity

        self.assertAlmostEqual(self.table.load_factor(), expected)

    def test_items_keys_and_values(self):
        self.table.insert("CSM", "Science Building")
        self.table.insert("ADMIN", "Administration Building")

        self.assertEqual(self.table.size, 2)
        self.assertEqual(set(self.table.keys()), {"CSM", "ADMIN"})
        self.assertEqual(
            set(self.table.values()),
            {"Science Building", "Administration Building"}
        )
        self.assertEqual(len(self.table.items()), 2)

    def test_get_stats(self):
        self.table.insert("CSM", "Science Building")

        stats = self.table.get_stats()

        self.assertEqual(stats["size"], 1)
        self.assertEqual(stats["capacity"], self.table.capacity)
        self.assertIn("load_factor", stats)
        self.assertIn("collisions", stats)
        self.assertIn("max_bucket_length", stats)

    # PRIME NUMBER HELPERS

    def test_is_prime(self):
        self.assertTrue(is_prime(2))
        self.assertTrue(is_prime(31))
        self.assertFalse(is_prime(10))
        self.assertFalse(is_prime(1))

    def test_next_prime(self):
        self.assertEqual(next_prime(10), 11)
        self.assertEqual(next_prime(31), 31)
        self.assertEqual(next_prime(32), 37)


# --- CAMPUS HASH INDEX TEST CLASS ---
class TestCampusHashIndex(unittest.TestCase):

    # --- TEST SETUP ---
    def setUp(self):
        self.graph = Graph()

        self.graph.add_node(
            Node(0, "College of Science and Mathematics", "CSM", "Building")
        )
        self.graph.add_node(
            Node(1, "Administration Building", "ADMIN", "Building")
        )
        self.graph.add_node(
            Node(2, "School of Management", "SOM", "Building")
        )

        self.graph.add_edge(
            Edge(0, "CSM", "ADMIN", 100)
        )
        self.graph.add_edge(
            Edge(1, "ADMIN", "SOM", 150)
        )

        self.index = CampusHashIndex(self.graph)

    # NODE LOOKUPS

    def test_find_node_by_abbreviation(self):
        node = self.index.find_node("CSM")

        self.assertIsNotNone(node)
        self.assertEqual(node.name, "College of Science and Mathematics")

    def test_find_node_by_full_name(self):
        node = self.index.find_node("College of Science and Mathematics")

        self.assertIsNotNone(node)
        self.assertEqual(node.abbreviation, "CSM")

    def test_find_node_by_id(self):
        node = self.index.find_node(1)

        self.assertIsNotNone(node)
        self.assertEqual(node.abbreviation, "ADMIN")

    def test_case_insensitive_lookup(self):
        node = self.index.find_node("csm")

        self.assertIsNotNone(node)
        self.assertEqual(node.abbreviation, "CSM")

    def test_find_nonexistent_node(self):
        self.assertIsNone(self.index.find_node("UNKNOWN"))

    # EDGE LOOKUPS

    def test_find_edge(self):
        edge = self.index.find_edge("0")

        self.assertIsNotNone(edge)
        self.assertEqual(edge.source, "CSM")
        self.assertEqual(edge.destination, "ADMIN")

    def test_find_edge_case_insensitive(self):
        edge = self.index.find_edge(" 0 ")

        self.assertIsNotNone(edge)
        self.assertEqual(edge.id, 0)

    # NODE SEARCH

    def test_search_nodes_exact_match(self):
        results = self.index.search_nodes("CSM")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].abbreviation, "CSM")

    def test_search_nodes_partial_match(self):
        results = self.index.search_nodes("Administration")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].abbreviation, "ADMIN")

    def test_search_nodes_no_match(self):
        results = self.index.search_nodes("Unknown Building")

        self.assertEqual(results, [])

    # REMOVAL

    def test_remove_node(self):
        removed = self.index.remove_node("CSM")

        self.assertEqual(removed.abbreviation, "CSM")
        self.assertIsNone(self.index.find_node("CSM"))
        self.assertIsNone(
            self.index.find_node("College of Science and Mathematics")
        )
        self.assertIsNone(self.index.find_node(0))

    def test_remove_edge(self):
        removed = self.index.remove_edge("0")

        self.assertEqual(removed.id, 0)
        self.assertIsNone(self.index.find_edge("0"))

    def test_build_campus_index(self):
        index = build_campus_index(self.graph)

        node = index.find_node("ADMIN")

        self.assertIsNotNone(node)
        self.assertEqual(node.name, "Administration Building")


# --- TEST RUNNER ---
if __name__ == "__main__":
    unittest.main()