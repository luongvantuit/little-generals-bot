import type { ComponentProps } from "react"

import { cn } from "@/lib/utils"

function Section({ className, ...props }: ComponentProps<"section">) {
  return (
    <section
      data-slot="section"
      className={cn("border-b border-sidebar-border px-4 pt-3 pb-4", className)}
      {...props}
    />
  )
}

function SectionHeader({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      data-slot="section-header"
      className={cn(
        "-mr-2 mb-2 flex h-8 items-center justify-between",
        className
      )}
      {...props}
    />
  )
}

function SectionTitle({ className, ...props }: ComponentProps<"h2">) {
  return (
    <h2
      data-slot="section-title"
      className={cn(
        "text-xs font-semibold tracking-widest text-muted-foreground uppercase",
        className
      )}
      {...props}
    />
  )
}

export { Section, SectionHeader, SectionTitle }
