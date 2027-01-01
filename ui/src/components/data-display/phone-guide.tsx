import { useTranslations } from "use-intl"

import { PillButton } from "@/components/general/pill-button"
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"

function PhoneGuide({ onDetect }: { onDetect: () => void }) {
  const t = useTranslations("phone")
  const steps = [
    t("stepDeveloper"),
    t("stepDebug"),
    t("stepCable"),
    t("stepChoose"),
  ]

  return (
    <Dialog>
      <DialogTrigger className="mt-3 text-sm text-muted-foreground underline underline-offset-2 hover:text-foreground">
        {t("open")}
      </DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{t("title")}</DialogTitle>
          <DialogDescription>{t("keep")}</DialogDescription>
        </DialogHeader>
        <ol
          data-slot="phone-guide"
          className="grid list-decimal gap-3 pl-5 text-sm marker:font-semibold"
        >
          {steps.map((step) => (
            <li key={step} className="pl-1">
              {step}
            </li>
          ))}
        </ol>
        <p className="text-sm text-muted-foreground">{t("wireless")}</p>
        <DialogClose asChild>
          <PillButton className="justify-self-end" onClick={onDetect}>
            {t("detect")}
          </PillButton>
        </DialogClose>
      </DialogContent>
    </Dialog>
  )
}

export { PhoneGuide }
