import { useCallback, useEffect, useState } from "react"

import { ask, Refusal, type Message, type State } from "@/lib/bridge"

const REFRESH_MS = 1000

const problemOf = (error: unknown): Message =>
  error instanceof Refusal
    ? error.reason
    : { code: "problem.other", values: { reason: String(error) } }

export function useBot() {
  const [state, setState] = useState<State>()
  const [problem, setProblem] = useState<Message>()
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
        setProblem(problemOf(error))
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
      setProblem(undefined)
      try {
        await action()
        await refresh()
      } catch (error) {
        setProblem(problemOf(error))
      } finally {
        setBusy("")
      }
    },
    [refresh]
  )

  return { state, problem, busy, act, dismiss: () => setProblem(undefined) }
}
