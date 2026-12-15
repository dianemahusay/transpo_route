# Group 3 
# Micarandayo, Sybil
# Jaca, Mary Gwyneth Grace
# Travero, Princess Dianne
# Arroyo, Natasha Christine
# Catacutan, Rhea Grace
# Mahusay, Diane

# --- PYTHON IMPORTS ---
import math
from collections import deque


class Node:
    def __init__(self, node_id, name, abbreviation,
                 node_type, latitude=None, longitude=None):

        self.id = node_id
        self.name = name
        self.abbreviation = abbreviation
        self.node_type = node_type
        
        # Geographical coordinates used for map visualization
        self.latitude = latitude
        self.longitude = longitude



# Represents a road connection between two nodes
class Edge:
    def __init__(self, edge_id, source, destination,
                 distance, bidirectional=True):

        # Ensure that the road distance is valid
        if not math.isfinite(distance) or distance <= 0:
            raise ValueError("Distance must be positive and finite.")

        self.id = edge_id
        self.source = source
        self.destination = destination
        self.distance = distance
        
        # True for two-way roads and False for one-way roads
        self.bidirectional = bidirectional
        
        # Use the road distance as the edge weight
        self.weight = distance


class Graph:
    def __init__(self):
        self.nodes = {}                  # Dictionary for storing nodes by their abbreviations
        self.edges = []                  # List for storing all road connections
        self.adjacency_list = {}         # Nested dictionary for storing neighbors and edge weights

    # Add a node
    def add_node(self, node):
        if node.abbreviation in self.nodes:                             # Prevent duplicate node abbreviations
            raise ValueError("Duplicate node abbreviation.")

        if any(n.id == node.id for n in self.nodes.values()):           # Prevent duplicate node IDs
            raise ValueError("Duplicate node ID.")

        self.nodes[node.abbreviation] = node
        self.adjacency_list[node.abbreviation] = {}

    # Add a road segment
    def add_edge(self, edge):
        if not self.node_exists(edge.source):                          # Check if the source node exists
            raise ValueError(f"Unknown node: {edge.source}")

        if not self.node_exists(edge.destination):                     # Check if the destination node exists
            raise ValueError(f"Unknown node: {edge.destination}")

        if edge.source == edge.destination:                            # Prevent a node from connecting to itself
            raise ValueError("Self-loops are not allowed.")

        if any(e.id == edge.id for e in self.edges):                   # Prevent duplicate edge IDs
            raise ValueError("Duplicate edge ID.")

        if self.edge_exists(edge.source, edge.destination):            # Prevent duplicate road connections
            raise ValueError("Duplicate road connection.")

        if edge.bidirectional and self.edge_exists(                     # Check for an existing reverse connection for two-way roads
                edge.destination, edge.source):
            raise ValueError("Duplicate reverse connection.")

        self.edges.append(edge)

        # Add the connection from source to destination
        self.adjacency_list[edge.source][edge.destination] = (
            edge.weight
        )

        # Add the reverse connection only for two-way roads
        if edge.bidirectional:
            self.adjacency_list[edge.destination][edge.source] = (
                edge.weight
            )

    def node_exists(self, abbreviation):
        return abbreviation in self.nodes

    def edge_exists(self, source, destination):
        return destination in self.adjacency_list.get(source, {})

    def get_node(self, abbreviation):
        return self.nodes.get(abbreviation)

    
    # Retrieve neighboring nodes and their corresponding weights
    def get_neighbors(self, abbreviation):
        return list(
            self.adjacency_list.get(abbreviation, {}).items()
        )

    # Retrieve the distance between two directly connected nodes
    def get_edge_weight(self, source, destination):
        return self.adjacency_list.get(source, {}).get(
            destination, float("inf")
        )

    def get_all_nodes(self):
        return list(self.nodes.values())

    def get_all_edges(self):
        return self.edges

    def get_node_count(self):
        return len(self.nodes)

    def get_edge_count(self):
        return len(self.edges)

    # --- GRAPH ANALYSIS ---
    # Check reachable nodes using BFS
    def get_reachable_nodes(self, start):
        if not self.node_exists(start):              # Return an empty set if the starting node does not exist
            return set()

        visited = {start}                            # Keep track of visited nodes to avoid repeated visits
        queue = deque([start])                      # Initialize the queue with the starting node

        while queue:
            current = queue.popleft()

            for neighbor in self.adjacency_list[current]:         # Explore all outgoing neighbors of the current node
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)

        return visited

    # Check if every node can reach every other node
    def is_connected(self):
        if not self.nodes:
            return False

        return all(                                         # This ensures connectivity while respecting road directions
            len(self.get_reachable_nodes(node)) == len(self.nodes)
            for node in self.nodes
        )

    # Identify isolated nodes
    def get_isolated_nodes(self):
        connected = set()

        for edge in self.edges:
            connected.add(edge.source)
            connected.add(edge.destination)

        return [
            node for node in self.nodes
            if node not in connected
        ]

    # Validate the graph based on the project requirements
    def validate_graph(self):
        return (
            self.get_edge_count() >= 20
            and self.is_connected()
        )

     # Display the adjacency list for testing and debugging
    def display_graph(self):
        for node, neighbors in self.adjacency_list.items():
            print(f"{node}: {neighbors}")
