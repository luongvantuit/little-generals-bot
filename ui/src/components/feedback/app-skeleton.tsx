import { Skeleton } from "@/components/ui/skeleton"
import { useSay } from "@/hooks/use-say"
import type { Message } from "@/lib/bridge"

const rows = (count: number) => Array.from({ length: count }, (_, i) => i)

function AppSkeleton({ problem }: { problem?: Message }) {
  const say = useSay()
  return (
    <div data-slot="app-skeleton" className="flex h-svh" aria-busy={!problem}>
      <aside className="flex w-64 shrink-0 flex-col border-r border-sidebar-border bg-sidebar">
        <div className="flex h-14 items-center gap-2.5 border-b border-sidebar-border px-4">
          <Skeleton className="size-7" />
          <Skeleton className="h-4 w-32" />
        </div>
        <div className="grid gap-5 border-b border-sidebar-border px-4 py-5">
          {rows(6).map((row) => (
            <Skeleton key={row} className="h-4 w-full" />
          ))}
        </div>
        <div className="grid gap-4 px-4 py-5">
          <Skeleton className="h-3 w-20" />
          <Skeleton className="h-10 w-full rounded-lg" />
          <Skeleton className="h-1 w-full" />
        </div>
      </aside>
      <main className="flex-1">
        <div className="dark grid gap-6 bg-sea px-6 pt-5 pb-4">
          <div className="flex justify-between">
            <div className="grid gap-2">
              <Skeleton className="h-7 w-36" />
              <Skeleton className="h-4 w-48" />
            </div>
            <Skeleton className="h-14 w-56" />
          </div>
          <Skeleton className="h-11 w-36 rounded-xl" />
        </div>
        {problem ? (
          <p role="alert" className="px-6 py-4 text-sm text-destructive">
            {say(problem)}
          </p>
        ) : (
          <div className="grid gap-6 px-6 py-4">
            {rows(6).map((row) => (
              <Skeleton key={row} className="h-4 w-full" />
            ))}
          </div>
        )}
      </main>
    </div>
  )
}

export { AppSkeleton }
