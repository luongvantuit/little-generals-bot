import type { Entry } from "@/lib/bridge"

const FAILURES = ["log.failed", "log.unexpected"]

export const isFailure = ({ message }: Entry) => FAILURES.includes(message.code)

export function readLog(log: Entry[]) {
  const steps = log.filter(({ message }) => message.code === "log.play")
  const last = steps.at(-1)?.message.values
  return {
    entries: log.filter(({ message }) => message.code !== "log.play"),
    step: last && { fights: Number(last.fights), losses: Number(last.losses) },
  }
}
