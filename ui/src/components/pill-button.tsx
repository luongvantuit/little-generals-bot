import type { ComponentProps } from "react"

import { ArrowRightIcon } from "@/components/ui/arrow-right"
import { Button } from "@/components/ui/button"
import { useIconMotion } from "@/hooks/use-icon-motion"
import { cn } from "@/lib/utils"

const LOOKS = {
  solid: "hover:bg-primary/85",
  line: "border-foreground/20 bg-transparent text-foreground hover:bg-foreground/5",
  stop: "border-destructive/40 bg-transparent text-destructive hover:bg-destructive/10",
}

type Props = Omit<ComponentProps<typeof Button>, "variant" | "size"> & {
  look?: keyof typeof LOOKS
  small?: boolean
}

export function PillButton({
  look = "solid",
  small,
  className,
  children,
  ...props
}: Props) {
  const [arrow, control] = useIconMotion()
  return (
    <Button
      className={cn(
        "rounded-full",
        small ? "h-8 px-4 text-sm" : "h-10 gap-2 px-5 text-[15px]",
        LOOKS[look],
        className
      )}
      {...control}
      {...props}
    >
      {children}
      {look === "solid" && !small && (
        <ArrowRightIcon ref={arrow} size={16} aria-hidden className="-mr-1" />
      )}
    </Button>
  )
}
