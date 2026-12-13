
from game_map import GRID, START, EXIT
from pathfinding import bfs

path = bfs(GRID, START, EXIT)

if path:
    print("Path found!")
    print("Path:", path)
    print("Number of steps:", len(path) - 1)
else:
    print("No path found.")
