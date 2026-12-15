# Group 3 
# Micarandayo, Sybil
# Jaca, Mary Gwyneth Grace
# Travero, Princess Dianne
# Arroyo, Natasha Christine
# Catacutan, Rhea Grace
# Mahusay, Diane


# --- PATH RECONSTRUCTION ---
def reconstruct_path(previous, destination):

    # Start from the destination
    path = []
    current = destination

    # Trace backward until there is no previous node
    while current is not None:
        path.append(current)
        current = previous[current]

    # Reverse the path to get start-to-destination order
    path.reverse()

    return path


# --- DIJKSTRA'S SHORTEST-PATH ALGORITHM ---
def dijkstra(graph, start, destination):

    # Check if starting point and destination exist
    if not graph.node_exists(start):
        raise ValueError(f"Unknown starting location: {start}")

    if not graph.node_exists(destination):
        raise ValueError(f"Unknown destination: {destination}")

    # LEVEL 2: Initialize data structures

    # Initialize distances
    distances = {}

    for node in graph.get_all_nodes():
        abbreviation = node.abbreviation
        distances[abbreviation] = float("inf")

    # Initialize previous nodes
    previous = {}

    for node in graph.get_all_nodes():
        abbreviation = node.abbreviation
        previous[abbreviation] = None

    # Initialize unvisited nodes
    unvisited = set(distances.keys())

    # Starting location has a distance of zero
    distances[start] = 0

    # LEVEL 3: Select the nearest unvisited node

    while unvisited:

        # Find the unvisited node with the smallest distance
        current = min(
            unvisited,
            key=lambda node: distances[node]
        )

        # Stop if the remaining nodes are unreachable
        if distances[current] == float("inf"):
            break

        # Stop if the destination has been reached
        if current == destination:
            break

        # Mark the current node as visited
        unvisited.remove(current)

        
        # LEVEL 4: Examine neighboring nodes

        for neighbor, weight in graph.get_neighbors(current):

            # Skip nodes that have already been visited
            if neighbor not in unvisited:
                continue

            # Calculate the new possible distance
            new_distance = distances[current] + weight

            # Check if the new route is shorter
            if new_distance < distances[neighbor]:

                # Update the shortest known distance
                distances[neighbor] = new_distance

                # Record the previous node
                previous[neighbor] = current

    # Check if the destination is unreachable
    if distances[destination] == float("inf"):
        return None, float("inf")

    # Reconstruct the shortest path
    path = reconstruct_path(previous, destination)

    # Return the path and its total distance
    return path, distances[destination]

