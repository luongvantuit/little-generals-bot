import { useCallback, useEffect, useState } from "react"

import { ask, type State } from "@/lib/bridge"

const REFRESH_MS = 1000

export function useBot() {
  const [state, setState] = useState<State>()
  const [problem, setProblem] = useState("")
  const [busy, setBusy] = useState("")

  const refresh = useCallback(async () => {
    setState(await ask((bridge) => bridge.state()))
  }, [])

  useEffect(() => {
    let timer = 0
    let open = true
    const tick = async () => {
      try {
        await refresh()
      } catch (error) {
        setProblem((error as Error).message)
      }
      if (open) timer = window.setTimeout(tick, REFRESH_MS)
    }
    void tick()
    return () => {
      open = false
      window.clearTimeout(timer)
    }
  }, [refresh])

  const act = useCallback(
    async (name: string, action: () => Promise<unknown>) => {
      setBusy(name)
      setProblem("")
      try {
        await action()
        await refresh()
      } catch (error) {
        setProblem((error as Error).message)
      } finally {
        setBusy("")
      }
    },
    [refresh]
  )

  return { state, problem, busy, act, dismiss: () => setProblem("") }
}
