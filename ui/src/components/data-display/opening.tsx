import { useFormatter } from "use-intl"

import { Countdown } from "@/components/data-display/countdown"

function Opening({ title, at }: { title: string; at?: string }) {
  const format = useFormatter()
  return (
    <div data-slot="opening" className="flex items-start justify-between gap-6">
      <div>
        <h1 className="text-2xl font-extrabold">{title}</h1>
        {at && (
          <p className="mt-1 text-sm text-foreground/85 first-letter:uppercase">
            {format.dateTime(new Date(at), "opening")}
          </p>
        )}
      </div>
      {at && <Countdown to={at} />}
    </div>
  )
}

export { Opening }
