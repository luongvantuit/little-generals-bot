from dataclasses import dataclass


@dataclass(frozen=True)
class Turns:
    prices: tuple[int, ...]
    usual: int
    least: int = 1
    places: int = 1

    def cost(self, count: int) -> int:
        return sum(self.prices[:count])


TURNS = {
    "voyage": Turns((0,) * 8, usual=3),
    "quick": Turns((0, 50, 100, 200, 300), usual=1),
    "inn": Turns((0, 50, 100, 150, 200), usual=1),
    "donate": Turns((0, 0, 20, 40, 60), usual=2, least=2),
    "dungeon": Turns((0, 0, 20, 30, 50, 100), usual=2, least=2, places=2),
}


def settled(chosen: dict) -> dict[str, int]:
    counts = {}
    for name, turns in TURNS.items():
        try:
            count = int(chosen.get(name, turns.usual))
        except (TypeError, ValueError):
            count = turns.usual
        counts[name] = min(max(count, turns.least), len(turns.prices))
    return counts
