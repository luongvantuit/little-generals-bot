import type { ComponentProps } from "react"

import { cn } from "@/lib/utils"

function StateBadge({ className, children, ...props }: ComponentProps<"span">) {
  return (
    <span
      data-slot="state-badge"
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full bg-ok-mark/12 px-3 py-1 text-[13px] font-medium text-ok tabular-nums",
        className
      )}
      {...props}
    >
      <span
        aria-hidden
        data-slot="state-badge-dot"
        className="size-1.5 rounded-full bg-ok-mark"
      />
      {children}
    </span>
  )
}

export { StateBadge }
