import { AnimatePresence, motion } from "motion/react"

export function RollingText({ text }: { text: string }) {
  return (
    <span className="inline-flex overflow-hidden" aria-label={text}>
      {[...text].map((letter, index) => (
        <span
          key={text.length - index}
          aria-hidden
          className="relative inline-block whitespace-pre"
        >
          <AnimatePresence initial={false} mode="popLayout">
            <motion.span
              key={letter}
              className="inline-block"
              initial={{ y: "-0.7em", opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              exit={{ y: "0.7em", opacity: 0 }}
              transition={{ duration: 0.3, ease: [0.2, 0.8, 0.1, 1] }}
            >
              {letter}
            </motion.span>
          </AnimatePresence>
        </span>
      ))}
    </span>
  )
}
