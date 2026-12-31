import { cn } from "@/lib/utils"

const TONES = {
  ok: { badge: "bg-ok-mark/12 text-ok", dot: "bg-ok-mark" },
  held: { badge: "bg-held-mark/15 text-held", dot: "bg-held-mark" },
}

type Props = { tone: keyof typeof TONES; text: string }

export function StateBadge({ tone, text }: Props) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[13px] font-medium tabular-nums",
        TONES[tone].badge
      )}
    >
      <span
        aria-hidden
        className={cn("size-1.5 rounded-full", TONES[tone].dot)}
      />
      {text}
    </span>
  )
}
