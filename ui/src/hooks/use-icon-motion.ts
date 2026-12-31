import { useRef } from "react"

type IconHandle = { startAnimation: () => void; stopAnimation: () => void }

export function useIconMotion() {
  const icon = useRef<IconHandle>(null)
  const start = () => icon.current?.startAnimation()
  const stop = () => icon.current?.stopAnimation()
  return [
    icon,
    {
      onMouseEnter: start,
      onMouseLeave: stop,
      onFocus: start,
      onBlur: stop,
    },
  ] as const
}
