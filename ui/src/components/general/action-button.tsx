import { cva } from "class-variance-authority"
import type { ComponentProps } from "react"

import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"

const actionButton = cva("rounded-xl font-bold", {
  variants: {
    look: {
      solid:
        "shadow-key hover:bg-primary hover:brightness-105 active:shadow-none",
      line: "border-foreground/25 bg-transparent text-foreground hover:bg-foreground/8",
    },
    small: {
      true: "h-8 rounded-lg px-3.5 text-[13px]",
      false: "h-11 px-6 text-base",
    },
  },
})

type Props = Omit<ComponentProps<typeof Button>, "variant" | "size"> & {
  look?: "solid" | "line"
  small?: boolean
}

function ActionButton({
  look = "solid",
  small = false,
  className,
  ...props
}: Props) {
  return (
    <Button
      className={cn(actionButton({ look, small }), className)}
      {...props}
    />
  )
}

export { ActionButton }
