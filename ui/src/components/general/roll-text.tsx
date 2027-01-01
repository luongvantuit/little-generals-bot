import { cva } from "class-variance-authority"

const line = cva(
  "block transition-transform duration-300 ease-[cubic-bezier(0.2,0,0,1)]",
  {
    variants: {
      place: {
        front:
          "group-hover/button:-translate-y-full group-focus-visible/button:-translate-y-full",
        behind:
          "absolute inset-0 translate-y-full group-hover/button:translate-y-0 group-focus-visible/button:translate-y-0",
      },
    },
  }
)

function RollText({ text }: { text: string }) {
  return (
    <span
      data-slot="roll-text"
      className="relative inline-flex overflow-hidden"
    >
      <span className={line({ place: "front" })}>{text}</span>
      <span aria-hidden className={line({ place: "behind" })}>
        {text}
      </span>
    </span>
  )
}

export { RollText }
