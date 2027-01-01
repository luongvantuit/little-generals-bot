import { useFormatter } from "use-intl"

import { Countdown } from "@/components/data-display/countdown"

type Props = { title: string; at?: string; note?: string }

function Opening({ title, at, note }: Props) {
  const format = useFormatter()
  return (
    <div data-slot="opening" className="flex items-start justify-between gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {note && <p className="mt-1 text-sm text-muted-foreground">{note}</p>}
        {at && (
          <p className="mt-1 text-sm text-muted-foreground first-letter:uppercase">
            {format.dateTime(new Date(at), "opening")}
          </p>
        )}
      </div>
      {at && <Countdown to={at} />}
    </div>
  )
}

export { Opening }
