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
from dijkstra import dijkstra, reconstruct_path


# --- DIJKSTRA TEST CLASS ---
class TestDijkstra(unittest.TestCase):

    # --- TEST SETUP ---
    def setUp(self):
        """Create a sample campus graph before each test."""

        self.graph = Graph()

        # Add sample campus buildings
        self.graph.add_node(
            Node(0, "College of Science and Mathematics", "CSM", "Building")
        )
        self.graph.add_node(
            Node(1, "Administration Building", "ADMIN", "Building")
        )
        self.graph.add_node(
            Node(2, "School of Management", "SOM", "Building")
        )
        self.graph.add_node(
            Node(3, "Library", "LIB", "Building")
        )
        self.graph.add_node(
            Node(4, "Kalimudan", "KAL", "Building")
        )

        # Add road connections
        self.graph.add_edge(Edge(0, "CSM", "ADMIN", 100))
        self.graph.add_edge(Edge(1, "CSM", "SOM", 200))
        self.graph.add_edge(Edge(2, "ADMIN", "SOM", 50))
        self.graph.add_edge(Edge(3, "ADMIN", "LIB", 150))
        self.graph.add_edge(Edge(4, "SOM", "KAL", 100))
        self.graph.add_edge(Edge(5, "LIB", "KAL", 50))

    # --- SHORTEST-PATH TESTS ---
    def test_shortest_path(self):
        path, distance = dijkstra(self.graph, "CSM", "SOM")

        self.assertEqual(path, ["CSM", "ADMIN", "SOM"])
        self.assertEqual(distance, 150)

    # Test alternative route
    def test_alternative_route(self):
        path, distance = dijkstra(self.graph, "CSM", "KAL")

        self.assertEqual(path, ["CSM", "ADMIN", "SOM", "KAL"])
        self.assertEqual(distance, 250)

    # Test direct shortest path
    def test_direct_route(self):
        path, distance = dijkstra(self.graph, "ADMIN", "LIB")

        self.assertEqual(path, ["ADMIN", "LIB"])
        self.assertEqual(distance, 150)

    # Test starting and destination are the same
    def test_same_start_and_destination(self):
        path, distance = dijkstra(self.graph, "CSM", "CSM")

        self.assertEqual(path, ["CSM"])
        self.assertEqual(distance, 0)

    # Test invalid starting location
    def test_invalid_start(self):
        with self.assertRaises(ValueError):
            dijkstra(self.graph, "UNKNOWN", "CSM")

    # Test invalid destination
    def test_invalid_destination(self):
        with self.assertRaises(ValueError):
            dijkstra(self.graph, "CSM", "UNKNOWN")

    # Test unreachable destination
    def test_unreachable_destination(self):
        isolated_graph = Graph()

        isolated_graph.add_node(
            Node(0, "College of Science and Mathematics", "CSM", "Building")
        )
        isolated_graph.add_node(
            Node(1, "Library", "LIB", "Building")
        )

        path, distance = dijkstra(isolated_graph, "CSM", "LIB")

        self.assertIsNone(path)
        self.assertEqual(distance, float("inf"))

    # Test path reconstruction
    def test_reconstruct_path(self):
        previous = {
            "CSM": None,
            "ADMIN": "CSM",
            "SOM": "ADMIN",
            "KAL": "SOM"
        }

        path = reconstruct_path(previous, "KAL")

        self.assertEqual(path, ["CSM", "ADMIN", "SOM", "KAL"])


# --- TEST RUNNER ---
if __name__ == "__main__":
    unittest.main()