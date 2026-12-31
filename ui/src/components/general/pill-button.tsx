import { cva } from "class-variance-authority"
import type { ComponentProps } from "react"

import { ArrowRightIcon } from "@/components/ui/arrow-right"
import { RollText } from "@/components/general/roll-text"
import { Button } from "@/components/ui/button"
import { useIconMotion } from "@/hooks/use-icon-motion"
import { cn } from "@/lib/utils"

const pillButton = cva("rounded-full", {
  variants: {
    look: {
      solid: "hover:bg-primary/85",
      line: "border-foreground/20 bg-transparent text-foreground hover:bg-foreground/5",
    },
    small: {
      true: "h-8 px-4 text-[13px]",
      false: "h-11 gap-2 px-5 text-[15px]",
    },
  },
})

type Props = Omit<
  ComponentProps<typeof Button>,
  "variant" | "size" | "children"
> & {
  children: string
  look?: "solid" | "line"
  small?: boolean
}

function PillButton({
  look = "solid",
  small = false,
  className,
  children,
  ...props
}: Props) {
  const [arrow, control] = useIconMotion()
  return (
    <Button
      className={cn(pillButton({ look, small }), className)}
      {...control}
      {...props}
    >
      <RollText text={children} />
      {look === "solid" && !small && (
        <ArrowRightIcon ref={arrow} size={16} aria-hidden className="-mr-1" />
      )}
    </Button>
  )
}

export { PillButton }
