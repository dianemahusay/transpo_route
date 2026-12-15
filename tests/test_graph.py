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


# --- GRAPH TEST CLASS ---
class TestGraph(unittest.TestCase):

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

    # --- NODE AND EDGE TESTS ---
    def test_add_node(self):
        self.assertEqual(self.graph.get_node_count(), 3)
        self.assertTrue(self.graph.node_exists("CSM"))
        self.assertTrue(self.graph.node_exists("ADMIN"))
        self.assertTrue(self.graph.node_exists("SOM"))

    # Test retrieving a node
    def test_get_node(self):
        node = self.graph.get_node("CSM")

        self.assertIsNotNone(node)
        self.assertEqual(node.name, "College of Science and Mathematics")
        self.assertEqual(node.abbreviation, "CSM")

    # Test adding an edge
    def test_add_edge(self):
        edge = Edge(0, "CSM", "ADMIN", 100)

        self.graph.add_edge(edge)

        self.assertEqual(self.graph.get_edge_count(), 1)
        self.assertTrue(self.graph.edge_exists("CSM", "ADMIN"))

    # Test edge weight
    def test_edge_weight(self):
        edge = Edge(0, "CSM", "ADMIN", 100)

        self.graph.add_edge(edge)

        self.assertEqual(
            self.graph.get_edge_weight("CSM", "ADMIN"), 100
        )

    # Test bidirectional connections
    def test_bidirectional_edge(self):
        edge = Edge(0, "CSM", "ADMIN", 100, bidirectional=True)

        self.graph.add_edge(edge)

        self.assertTrue(self.graph.edge_exists("CSM", "ADMIN"))
        self.assertTrue(self.graph.edge_exists("ADMIN", "CSM"))

    # Test one-way connections
    def test_one_way_edge(self):
        edge = Edge(0, "CSM", "ADMIN", 100, bidirectional=False)

        self.graph.add_edge(edge)

        self.assertTrue(self.graph.edge_exists("CSM", "ADMIN"))
        self.assertFalse(self.graph.edge_exists("ADMIN", "CSM"))

    # Test getting neighbors
    def test_get_neighbors(self):
        self.graph.add_edge(Edge(0, "CSM", "ADMIN", 100))

        neighbors = self.graph.get_neighbors("CSM")

        self.assertIn(("ADMIN", 100), neighbors)

    # Test duplicate node abbreviation
    def test_duplicate_node(self):
        duplicate = Node(
            3, "Another Building", "CSM", "Building"
        )

        with self.assertRaises(ValueError):
            self.graph.add_node(duplicate)

    # Test duplicate node ID
    def test_duplicate_node_id(self):
        duplicate = Node(
            0, "Another Building", "NEW", "Building"
        )

        with self.assertRaises(ValueError):
            self.graph.add_node(duplicate)

    # Test invalid edge distance
    def test_invalid_edge_distance(self):
        with self.assertRaises(ValueError):
            Edge(0, "CSM", "ADMIN", -50)

        with self.assertRaises(ValueError):
            Edge(1, "CSM", "ADMIN", 0)

    # Test connecting nonexistent nodes
    def test_invalid_edge_nodes(self):
        edge = Edge(0, "CSM", "UNKNOWN", 100)

        with self.assertRaises(ValueError):
            self.graph.add_edge(edge)

    # Test duplicate edge
    def test_duplicate_edge(self):
        self.graph.add_edge(Edge(0, "CSM", "ADMIN", 100))

        with self.assertRaises(ValueError):
            self.graph.add_edge(Edge(1, "CSM", "ADMIN", 150))

    # Test self-loop
    def test_self_loop(self):
        edge = Edge(0, "CSM", "CSM", 100)

        with self.assertRaises(ValueError):
            self.graph.add_edge(edge)

    # Test isolated nodes
    def test_isolated_nodes(self):
        self.graph.add_edge(Edge(0, "CSM", "ADMIN", 100))

        isolated = self.graph.get_isolated_nodes()

        self.assertIn("SOM", isolated)

    # Test connectivity
    def test_is_connected(self):
        self.graph.add_edge(Edge(0, "CSM", "ADMIN", 100))
        self.graph.add_edge(Edge(1, "ADMIN", "SOM", 150))

        self.assertTrue(self.graph.is_connected())


# --- TEST RUNNER ---
if __name__ == "__main__":
    unittest.main()