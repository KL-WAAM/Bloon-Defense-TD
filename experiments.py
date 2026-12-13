
from game_map import GRID, START, EXIT
from pathfinding import bfs

PATH = bfs(GRID, START, EXIT)

TOWER_POSITION = (5, 2)
TOWER_RANGE = 2
MAX_ENEMIES = 5

STRATEGIES = ["First", "Last", "Strongest"]


def run_experiment(strategy, damage=50):
    enemies = []
    next_id = 1
    spawned = 0
    turn = 0
    hits = 0
    defeated = 0
    escaped = 0

    while True:
        turn += 1

        # Spawn an enemy every three turns, starting on turn 1.
        if spawned < MAX_ENEMIES and (turn - 1) % 3 == 0:
            enemies.append({
                "id": next_id,
                "index": 0,
                "health": 100,
                "escaped": False,
            })
            next_id += 1
            spawned += 1

        # Move all active enemies.
        for enemy in enemies:
            if (
                enemy["health"] > 0
                and not enemy["escaped"]
                and enemy["index"] < len(PATH) - 1
            ):
                enemy["index"] += 1

        # Find enemies within tower range.
        tx, ty = TOWER_POSITION
        targets = []

        for enemy in enemies:
            if enemy["health"] <= 0 or enemy["escaped"]:
                continue

            ex, ey = PATH[enemy["index"]]
            distance = abs(ex - tx) + abs(ey - ty)

            if distance <= TOWER_RANGE:
                targets.append(enemy)

        # Select the target using the chosen strategy.
        if targets:
            if strategy == "First":
                target = max(targets, key=lambda e: e["index"])
            elif strategy == "Last":
                target = min(targets, key=lambda e: e["index"])
            else:
                target = max(
                    targets,
                    key=lambda e: (e["health"], -e["index"]),
                )

            target["health"] = max(0, target["health"] - damage)
            hits += 1

            if target["health"] == 0:
                defeated += 1

        # Count enemies that reach the exit alive.
        for enemy in enemies:
            if (
                enemy["health"] > 0
                and not enemy["escaped"]
                and enemy["index"] == len(PATH) - 1
            ):
                enemy["escaped"] = True
                escaped += 1

        # Finish when all five enemies have spawned and are resolved.
        if spawned == MAX_ENEMIES and all(
            e["health"] <= 0 or e["escaped"]
            for e in enemies
        ):
            break

    return {
        "strategy": strategy,
        "defeated": defeated,
        "escaped": escaped,
        "hits": hits,
        "turns": turn,
    }


def main():
    results = [
        run_experiment(strategy)
        for strategy in STRATEGIES
    ]

    print("\nTOWER TARGETING STRATEGY COMPARISON")
    print("-" * 66)
    print(
        f"{'Strategy':<14}"
        f"{'Defeated':>10}"
        f"{'Escaped':>10}"
        f"{'Hits':>10}"
        f"{'Turns':>10}"
    )
    print("-" * 66)

    for result in results:
        print(
            f"{result['strategy']:<14}"
            f"{result['defeated']:>10}"
            f"{result['escaped']:>10}"
            f"{result['hits']:>10}"
            f"{result['turns']:>10}"
        )

    # Rank by most defeated, fewest escaped, then fewest hits.
    winner = max(
        results,
        key=lambda r: (
            r["defeated"],
            -r["escaped"],
            -r["hits"],
            -r["turns"],
        ),
    )

    print("-" * 66)
    print("Best result under this ranking:", winner["strategy"])


if __name__ == "__main__":
    main()
