import type { Counted, Errand, State, Turns } from "@/lib/bridge"

export function isCounted(
  errand: Errand,
  turns: Record<Counted, Turns>
): errand is Counted {
  return errand in turns
}

export function costOf({ prices }: Turns, count: number): number {
  return prices.slice(0, count).reduce((sum, price) => sum + price, 0)
}

const MOST_PAID_REFRESHES = 20
const REFRESH_PRICE = 30

export function costOfAll({ settings, turns }: State): number {
  const refreshes =
    settings.use_up_energy && settings.errands.includes("voyage")
      ? MOST_PAID_REFRESHES * REFRESH_PRICE
      : 0
  return settings.errands
    .filter((errand) => isCounted(errand, turns))
    .reduce(
      (sum, errand) => sum + costOf(turns[errand], settings.turns[errand]),
      refreshes
    )
}
