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
from mst import (
    UnionFind,
    kruskal_mst,
    build_road_network_mst
)


# --- UNION-FIND TEST CLASS ---
class TestUnionFind(unittest.TestCase):

    # --- TEST SETUP ---
    def setUp(self):
        self.uf = UnionFind(["CSM", "ADMIN", "SOM", "LIB"])

    # Test finding the root of a node
    def test_find(self):
        self.assertEqual(self.uf.find("CSM"), "CSM")

    # Test joining two separate groups
    def test_union(self):
        result = self.uf.union("CSM", "ADMIN")

        self.assertTrue(result)
        self.assertEqual(
            self.uf.find("CSM"),
            self.uf.find("ADMIN")
        )

    # Test preventing cycles
    def test_union_same_group(self):
        self.uf.union("CSM", "ADMIN")

        result = self.uf.union("CSM", "ADMIN")

        self.assertFalse(result)

    # Test connecting multiple groups
    def test_multiple_unions(self):
        self.uf.union("CSM", "ADMIN")
        self.uf.union("ADMIN", "SOM")

        self.assertEqual(
            self.uf.find("CSM"),
            self.uf.find("SOM")
        )

        self.assertNotEqual(
            self.uf.find("CSM"),
            self.uf.find("LIB")
        )


# --- KRUSKAL MST TEST CLASS ---
class TestKruskalMST(unittest.TestCase):

    # --- TEST SETUP ---
    def setUp(self):
        # Sample campus road network
        self.nodes = ["CSM", "ADMIN", "SOM", "LIB"]

        self.roads = [
            ("CSM", "ADMIN", 100, 0),
            ("CSM", "SOM", 200, 1),
            ("ADMIN", "SOM", 50, 2),
            ("ADMIN", "LIB", 150, 3),
            ("SOM", "LIB", 100, 4),
        ]

    # Test minimum spanning tree
    def test_mst_total_length(self):
        result = kruskal_mst(self.nodes, self.roads)

        self.assertEqual(result["total_length"], 250)

    # Test number of selected roads
    def test_mst_edge_count(self):
        result = kruskal_mst(self.nodes, self.roads)

        self.assertEqual(len(result["core_roads"]), len(self.nodes) - 1)

    # Test whether the MST is connected
    def test_mst_connected(self):
        result = kruskal_mst(self.nodes, self.roads)

        self.assertTrue(result["connected"])

    # Test whether the shortest roads are selected
    def test_mst_selected_roads(self):
        result = kruskal_mst(self.nodes, self.roads)

        selected_distances = sorted(
            road[2] for road in result["core_roads"]
        )

        self.assertEqual(selected_distances, [50, 100, 100])

    # Test total length of all roads
    def test_all_roads_length(self):
        result = kruskal_mst(self.nodes, self.roads)

        self.assertEqual(result["all_roads_length"], 600)

    # Test length saved
    def test_length_saved(self):
        result = kruskal_mst(self.nodes, self.roads)

        self.assertEqual(result["length_saved"], 350)

    # Test that the algorithm rejects roads that create cycles
    
    def test_cycle_prevention(self):
        result = kruskal_mst(self.nodes, self.roads)

        accepted_roads = [
            road for road, status in result["steps"]
            if status == "accepted"
        ]

        rejected_roads = [
            road for road, status in result["steps"]
            if status == "rejected"
        ]

        # A spanning tree must have exactly N - 1 accepted roads
        self.assertEqual(len(accepted_roads), len(self.nodes) - 1)

        # No cycle-forming road should be accepted
        self.assertLessEqual(len(accepted_roads), len(self.nodes) - 1)

        # Verify that the selected roads do not create a cycle
        uf = UnionFind(self.nodes)

        for road in accepted_roads:
            source, destination = road[0], road[1]

            self.assertTrue(uf.union(source, destination))

        # Verify that the result has the correct total weight
        self.assertEqual(result["total_length"], 250)


    # Test disconnected graph
    def test_disconnected_graph(self):
        nodes = ["CSM", "ADMIN", "SOM", "LIB"]

        roads = [
            ("CSM", "ADMIN", 100, 0),
            ("SOM", "LIB", 150, 1),
        ]

        result = kruskal_mst(nodes, roads)

        self.assertFalse(result["connected"])
        self.assertEqual(len(result["core_roads"]), 2)

    # Test empty graph
    def test_empty_graph(self):
        result = kruskal_mst([], [])

        self.assertEqual(result["total_length"], 0)
        self.assertFalse(result["connected"])

    # Test single node
    def test_single_node(self):
        result = kruskal_mst(["CSM"], [])

        self.assertEqual(result["total_length"], 0)
        self.assertTrue(result["connected"])


# --- MST GRAPH-INTEGRATION TEST CLASS ---
class TestBuildRoadNetworkMST(unittest.TestCase):

    # --- TEST SETUP ---
    def setUp(self):
        self.graph = Graph()

        # Add campus nodes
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

        # Add campus roads
        self.graph.add_edge(Edge(0, "CSM", "ADMIN", 100))
        self.graph.add_edge(Edge(1, "CSM", "SOM", 200))
        self.graph.add_edge(Edge(2, "ADMIN", "SOM", 50))
        self.graph.add_edge(Edge(3, "ADMIN", "LIB", 150))
        self.graph.add_edge(Edge(4, "SOM", "LIB", 100))

    # Test integration with Graph
    def test_build_road_network_mst(self):
        result = build_road_network_mst(self.graph)

        self.assertTrue(result["connected"])
        self.assertEqual(result["total_length"], 250)
        self.assertEqual(len(result["core_roads"]), 3)

    # Test selected roads contain valid nodes
    def test_mst_uses_existing_nodes(self):
        result = build_road_network_mst(self.graph)

        for road in result["core_roads"]:
            self.assertIn(road[0], self.graph.nodes)
            self.assertIn(road[1], self.graph.nodes)


# --- TEST RUNNER ---
if __name__ == "__main__":
    unittest.main()