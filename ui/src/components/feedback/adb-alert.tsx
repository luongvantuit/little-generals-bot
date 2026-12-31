import { useTranslations } from "use-intl"

import { ActionButton } from "@/components/general/action-button"

const TERMS = "https://developer.android.com/studio/terms"

type Props = { installing: boolean; onInstall: () => void }

function AdbAlert({ installing, onInstall }: Props) {
  const t = useTranslations("adb")
  return (
    <div
      data-slot="adb-alert"
      role="status"
      className="flex items-center justify-between gap-4 border-b bg-wash px-6 py-3 text-sm"
    >
      <div>
        <p className="font-bold">{t("missing")}</p>
        <p className="text-muted-foreground">
          {t("terms")}{" "}
          <a
            href={TERMS}
            target="_blank"
            rel="noreferrer"
            className="underline underline-offset-2"
          >
            {t("license")}
          </a>
          .
        </p>
      </div>
      <ActionButton small disabled={installing} onClick={onInstall}>
        {installing ? t("installing") : t("install")}
      </ActionButton>
    </div>
  )
}

export { AdbAlert }
