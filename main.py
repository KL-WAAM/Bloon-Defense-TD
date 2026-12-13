
import mesa


class Enemy(mesa.Agent):
    """An enemy that moves through the tower-defense map."""

    def __init__(self, model):
        super().__init__(model)
        self.position = 0
        self.health = 100

    def step(self):
        if self.health > 0:
            self.position += 1


class Tower(mesa.Agent):
    """A tower that attacks enemies."""

    def __init__(self, model):
        super().__init__(model)
        self.damage = 25
        self.attack_range = 2

    def step(self):
        for enemy in self.model.agents:
            if isinstance(enemy, Enemy) and enemy.health > 0:
                distance = abs(enemy.position - 3)

                if distance <= self.attack_range:
                    enemy.health -= self.damage
                    print(
                        f"Tower attacks enemy! "
                        f"Enemy health: {max(0, enemy.health)}"
                    )
                    break


class TowerDefenseModel(mesa.Model):
    """Controls the tower-defense simulation."""

    def __init__(self):
        super().__init__()

        self.enemy = Enemy(self)
        self.tower = Tower(self)

    def step(self):
        self.enemy.step()
        self.tower.step()

        print(
            f"Enemy position: {self.enemy.position}, "
            f"Health: {max(0, self.enemy.health)}"
        )


if __name__ == "__main__":
    model = TowerDefenseModel()

    for turn in range(10):
        print(f"\n--- Turn {turn + 1} ---")
        model.step()
