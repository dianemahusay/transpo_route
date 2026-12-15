# Group 3 
# Micarandayo, Sybil
# Jaca, Mary Gwyneth Grace
# Travero, Princess Dianne
# Arroyo, Natasha Christine
# Catacutan, Rhea Grace
# Mahusay, Diane


# --- UNION-FIND DATA STRUCTURE ---
class UnionFind:
    def __init__(self, nodes):
        # Each node starts in its own group
        self.parent = {node: node for node in nodes}
        self.rank = {node: 0 for node in nodes}

    # Find the leader of a node's group
    def find(self, node):
        if self.parent[node] != node:
            # Point directly to the leader to speed up later lookups
            self.parent[node] = self.find(self.parent[node])

        return self.parent[node]

    # Join two groups, return False if already in the same group
    def union(self, a, b):
        root_a = self.find(a)
        root_b = self.find(b)

        # Same group means this road would make a cycle
        if root_a == root_b:
            return False

        # Attach the shorter tree under the taller one
        if self.rank[root_a] < self.rank[root_b]:
            root_a, root_b = root_b, root_a

        self.parent[root_b] = root_a

        if self.rank[root_a] == self.rank[root_b]:
            self.rank[root_a] += 1

        return True

# --- KRUSKAL'S ALGORITHM ---
# Each road is (source, destination, distance, edge_id)
def kruskal_mst(nodes, roads):
    union_find = UnionFind(nodes)
    core_roads = []
    steps = []
    total_length = 0

    # Sort roads from shortest to longest, ties broken by name
    sorted_roads = sorted(
        roads, key=lambda r: (r[2], str(r[0]), str(r[1]))
    )

    for road in sorted_roads:
        source, destination, distance = road[0], road[1], road[2]

        # Keep the road only if it does not create a cycle
        if union_find.union(source, destination):
            core_roads.append(road)
            total_length += distance
            steps.append((road, "accepted"))
        else:
            steps.append((road, "rejected"))

        # A tree with N nodes has N - 1 roads, so stop when complete
        if len(core_roads) == len(nodes) - 1:
            break

    # Length of all roads, for comparison with the tree
    all_roads_length = sum(road[2] for road in roads)

    return {
        "core_roads": core_roads,
        "total_length": total_length,
        "all_roads_length": all_roads_length,
        "length_saved": all_roads_length - total_length,
        "steps": steps,
        "connected": len(nodes) > 0 and len(core_roads) == len(nodes) - 1
    }

# --- GRAPH-TO-MST ADAPTER ---
def build_road_network_mst(graph):
    nodes = [node.abbreviation for node in graph.get_all_nodes()]

    # One-way roads are treated as two-way, the tree only checks links
    roads = [
        (edge.source, edge.destination, edge.distance, edge.id)
        for edge in graph.get_all_edges()
    ]

    return kruskal_mst(nodes, roads)

# --- MST RESULT DISPLAY ---
def print_mst_result(result):
    print("\n===== KRUSKAL'S STEPS =====")

    print(
        f"{'SOURCE':<12}"
        f"{'DESTINATION':<15}"
        f"{'DISTANCE (m)':>15}"
        f"{'STATUS':>12}"
    )

    for road, status in result["steps"]:
        print(
            f"{road[0]:<12}"
            f"{road[1]:<15}"
            f"{road[2]:>15.2f}"
            f"{status:>12}"
        )

    print("\n===== CORE ROAD NETWORK (MST) =====")

    print(
        f"{'ID':<8}"
        f"{'SOURCE':<12}"
        f"{'DESTINATION':<15}"
        f"{'DISTANCE (m)':>15}"
    )

    for road in result["core_roads"]:
        print(
            f"{road[3]:<8}"
            f"{road[0]:<12}"
            f"{road[1]:<15}"
            f"{road[2]:>15.2f}"
        )

    print("\n===== LENGTH SUMMARY =====")
    print(f"Core network length: {result['total_length']:.2f} m")
    print(f"All roads length: {result['all_roads_length']:.2f} m")
    print(f"Length not needed to stay connected: "
          f"{result['length_saved']:.2f} m")
    print("Connected:", result["connected"])
