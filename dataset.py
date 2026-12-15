# Group 3 
# Micarandayo, Sybil
# Jaca, Mary Gwyneth Grace
# Travero, Princess Dianne
# Arroyo, Natasha Christine
# Catacutan, Rhea Grace
# Mahusay, Diane

# --- PROJECT IMPORTS ---
from graph import Node, Edge, Graph

# --- CAMPUS NODE DATA ---
# Node ID, Name, Abbreviation, Node Type
NODE_DATA = [
    (0, "CSM", "CSM", "Building"),
    (1, "Administration Building", "ADMIN", "Building"),
    (2, "School of Management", "SOM", "Building"),
    (3, "EBL Dormitory", "EBL", "Building"),
    (4, "Carim", "CARIM", "Building"),
    (5, "Cultural Complex", "CCOM", "Building"),
    (6, "Sports Complex / DHK", "SCOM", "Building"),
    (7, "Library", "LIB", "Building"),
    (8, "Kalimudan", "KAL", "Building"),

    (9, "Intersection 1", "INT01", "Intersection"),
    (10, "Intersection 2", "INT02", "Intersection"),
    (11, "Intersection 3", "INT03", "Intersection"),
    (12, "Intersection 4", "INT04", "Intersection"),
    (13, "Intersection 5", "INT05", "Intersection"),
    (14, "Intersection 6", "INT06", "Intersection"),
    (15, "Intersection 7", "INT07", "Intersection"),
    (16, "Intersection 8", "INT08", "Intersection"),
    (17, "Intersection 9", "INT09", "Intersection"),
    (18, "Intersection 10", "INT10", "Intersection"),
    (19, "Intersection 11", "INT11", "Intersection"),
    (20, "Intersection 12", "INT12", "Intersection"),
    (21, "Intersection 13", "INT13", "Intersection"),
    (22, "Intersection 14", "INT14", "Intersection"),
    (23, "Intersection 15", "INT15", "Intersection"),
    (24, "Intersection 16", "INT16", "Intersection"),
    (25, "Intersection 17", "INT17", "Intersection")
]


# Edge ID, Source, Destination, Distance (m), Bidirectional
# True  = Two-way road
# False = One-way road

# Edge ID, Source, Destination, Distance (m), Bidirectional
# True  = Two-way road
# False = One-way road

EDGE_DATA = [

    # SPORTS COMPLEX / DHK ROAD NETWORK
    ("E01", "INT14", "INT15", 700, True),
    ("E02", "INT14", "INT11", 300, True),
    ("E03", "INT09", "INT12", 300, True),
    ("E04", "INT11", "INT15", 200, True),
    ("E05", "INT12", "INT13", 330, True),
    ("E06", "INT15", "SCOM", 25, True),

    # CSM ROAD CONNECTIONS
    ("E07", "INT11", "INT10", 500, True),
    ("E08", "INT10", "CSM", 30, True),

    # CULTURAL COMPLEX AND SOM ACCESS
    ("E10", "INT12", "CCOM", 15, True),
    ("E11", "INT13", "SOM", 20, True),

    # LIBRARY ROAD CONNECTIONS
    ("E12", "INT09", "INT08", 450, True),
    ("E13", "INT08", "LIB", 38, True),

    # MAIN CAMPUS ROAD CONNECTIONS
    ("E14", "INT01", "INT07", 280, True),
    ("E15", "INT01", "INT02", 90, True),
    ("E16", "INT02", "INT03", 70, True),
    ("E17", "INT03", "INT04", 200, True),
    ("E18", "INT03", "KAL", 25, True),
    ("E19", "INT04", "INT05", 200, True),

    # ADMIN CIRCULAR ROAD (COUNTERCLOCKWISE)
    ("E20", "ADMIN", "INT07", 20, False),
    ("E21", "INT06", "ADMIN", 40, False),
    ("E22", "INT05", "INT06", 10, False),
    ("E23", "INT07", "INT05", 23, False),

    # UNIVERSITY AVENUE CONNECTION
    ("E24", "INT13", "INT06", 220, True),

    # EBL ROAD CONNECTIONS
    ("E25", "INT16", "INT08", 50, True),
    ("E26", "INT01", "INT16", 50, True),
    ("E27", "INT16", "EBL", 20, True),

    # CARIM ROAD CONNECTIONS
    ("E28", "INT09", "INT17", 50, True),
    ("E29", "INT17", "INT10", 300, True),
    ("E30", "INT17", "CARIM", 15, True),

]


# --- BUILDING ACCESS POINTS ---
BUILDING_ACCESS = {
    "CSM": "INT10",
    "ADMIN": "INT07",
    "SOM": "INT13",
    "EBL": "INT16",
    "CARIM": "INT17",
    "CCOM": "INT12",
    "SCOM": "INT15",
    "LIB": "INT08",
    "KAL": "INT03",
}

# --- CAMPUS COORDINATES ---
UPMIN_COORDS = {
    "ADMIN": (7.0857, 125.4849),  # CHSS Admin Building (west of Oblation Circle)
    "SOM": (7.0870, 125.4841),  # School of Management (north, University Ave)
    "LIB": (7.0848, 125.48385),  # UP Mindanao Library (west-center)
    "EBL": (
        7.0840,
        125.4852,
    ),  
    "KAL": (
        7.0849,
        125.4869,
    ),  # Kalimudan Covered Court (east, past Student Center Lane)
    "CSM": (7.08355, 125.477580),        # College of Science & Math (further west)
    "CARIM": (7.0845, 125.4793),        # Between CSM and University Ave / SOM
    "CCOM": (7.0867, 125.4813),         # Cultural Complex (east of SOM along Univ Ave)
    "SCOM": (7.0864, 125.47178),        # Sports Complex / DHK (northwest campus)
    # --- INTERSECTIONS (Snapped to the actual roads between those buildings) ---
    "INT01": (7.0842, 125.485775),      # Bagobo Road north of EBL Dormitory
    "INT02": (7.0842, 125.48658),        # Bagobo Rd & road heading south from Oblation
    "INT03": (7.0849, 125.48668),        # Bagobo Rd & Student Center Lane (by Kalimudan)
    "INT04": (7.08616, 125.486831),      # Student Center Lane & University Ave (east)
    "INT05": (7.0859, 125.48557),        # South-east side of Oblation Circle
    "INT06": (7.0861, 125.48528),        # North-east side of Oblation Circle
    "INT07": (7.08556, 125.48539),       # West side of Oblation Circle (by ADMIN)
    "INT08": (7.0843, 125.48394),        # Bagobo Rd south of Library
    "INT09": (7.0844, 125.4801),         # University Ave south of SOM
    "INT10": (7.0844, 125.4777),         # University Ave junction south of CSM
    "INT11": (7.0846, 125.47223),        # Road heading north toward Sports Complex
    "INT12": (7.08658, 125.48170),       # East side of Sports Complex loop
    "INT13": (7.08680, 125.48435),       # Northeast corner of Sports Complex loop
    "INT14": (7.084766, 125.46947),      # Northwest corner of Sports Complex loop
    "INT15": (7.08628, 125.47223),       # South entrance to Sports Complex / DHK
    "INT16": (7.084211, 125.48510),
    "INT17": (7.08442, 125.47948)
}

# CONSTRUCT THE GRAPH
def build_graph(node_data=None, edge_data=None):


    graph = Graph()              # Initialize an empty graph
    errors = []                  # Store errors encountered during graph construction

    # Use default datasets when none are provided
    if node_data is None:
        node_data = NODE_DATA

    if edge_data is None:
        edge_data = EDGE_DATA

    # Dynamically create nodes
    for record in node_data:
        try:
            node = Node(*record)
            node_id, name, abbreviation, node_type = record

            # Retrieve hardcoded coordinates
            latitude, longitude = UPMIN_COORDS.get(
                abbreviation,
                (None, None)
            )

            # Create a Node object with its attributes and coordinates
            node = Node(
                node_id,
                name,
                abbreviation,
                node_type,
                latitude,
                longitude
            )
            graph.add_node(node)
            
        # Record invalid node data without stopping graph construction
        except (ValueError, TypeError) as error:
            errors.append(f"Node {record}: {error}")

    # Dynamically create edges
    for record in edge_data:
        try:
            edge = Edge(*record)                 # Create an Edge object by unpacking the road attributes
            graph.add_edge(edge)                 # Add the road connection to the graph

        except (ValueError, TypeError) as error:
            errors.append(f"Edge {record}: {error}")

    return graph, errors
