import type { ReactNode } from "react"

type Props = { title: string; action?: ReactNode; children: ReactNode }

export function Section({ title, action, children }: Props) {
  return (
    <section className="border-b border-sidebar-border px-4 pt-3 pb-4">
      <div className="-mr-2 mb-2 flex h-8 items-center justify-between">
        <h2 className="text-xs font-semibold tracking-widest text-muted-foreground uppercase">
          {title}
        </h2>
        {action}
      </div>
      {children}
    </section>
  )
}
