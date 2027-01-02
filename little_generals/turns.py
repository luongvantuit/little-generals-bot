from dataclasses import dataclass


@dataclass(frozen=True)
class Turns:
    prices: tuple[int, ...]
    usual: int
    least: int = 1


TURNS = {
    "quick": Turns((0, 50, 100, 200, 300), usual=1),
    "inn": Turns((0, 50, 100, 150, 200), usual=1),
    "donate": Turns((0, 0, 20, 40, 60), usual=2, least=2),
}

VOYAGES = {4: 2, 6: 3, 8: 4, 12: 5, 16: 6}
MORE_SWEEPS = (20, 30, 50, 100, *(200,) * 8)
SWEEPS = {
    sum(MORE_SWEEPS[first:last]) for first in range(len(MORE_SWEEPS)) for last in range(first + 1, len(MORE_SWEEPS) + 1)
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


CLIMBS = ("main", "trial", "nightmare", "souls")
USUAL_LOSSES = 3
MOST_LOSSES = 999


def climb_limits(chosen: dict) -> dict[str, int]:
    limits = {}
    for name in CLIMBS:
        try:
            limits[name] = min(max(int(chosen.get(name, USUAL_LOSSES)), 0), MOST_LOSSES)
        except (TypeError, ValueError):
            limits[name] = USUAL_LOSSES
    return limits
