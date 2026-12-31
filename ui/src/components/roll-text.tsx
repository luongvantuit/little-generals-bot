const MOVE =
  "block transition-transform duration-300 ease-[cubic-bezier(0.2,0,0,1)]"

export function RollText({ text }: { text: string }) {
  return (
    <span className="relative inline-flex overflow-hidden">
      <span
        className={`${MOVE} group-hover/button:-translate-y-full group-focus-visible/button:-translate-y-full`}
      >
        {text}
      </span>
      <span
        aria-hidden
        className={`${MOVE} absolute inset-0 translate-y-full group-hover/button:translate-y-0 group-focus-visible/button:translate-y-0`}
      >
        {text}
      </span>
    </span>
  )
}
