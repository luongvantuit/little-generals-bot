import { AnimatePresence, motion } from "motion/react"
import { useTranslations } from "use-intl"

function WorkBar({ active }: { active: boolean }) {
  const t = useTranslations("app")
  return (
    <AnimatePresence>
      {active && (
        <motion.div
          data-slot="work-bar"
          role="progressbar"
          aria-label={t("running")}
          className="absolute inset-x-0 bottom-0 h-0.5 overflow-hidden bg-wash"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
        >
          <div className="h-full w-2/5 animate-sweep bg-brand motion-reduce:w-full motion-reduce:animate-none" />
        </motion.div>
      )}
    </AnimatePresence>
  )
}

export { WorkBar }
