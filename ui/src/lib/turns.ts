import type { Counted, Errand, State, Turns } from "@/lib/bridge"

export function isCounted(
  errand: Errand,
  turns: Record<Counted, Turns>
): errand is Counted {
  return errand in turns
}

export function costOf({ prices, places }: Turns, count: number): number {
  return prices.slice(0, count).reduce((sum, price) => sum + price, 0) * places
}

export function costOfAll({ settings, turns }: State): number {
  return settings.errands
    .filter((errand) => isCounted(errand, turns))
    .reduce(
      (sum, errand) => sum + costOf(turns[errand], settings.turns[errand]),
      0
    )
}
