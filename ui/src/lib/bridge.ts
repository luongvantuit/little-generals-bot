export type Mode = "sea" | "hero" | "daily"

export const ERRANDS = [
  "mail",
  "sign",
  "idle",
  "voyage",
  "quick",
  "tower",
  "likes",
  "inn",
  "donate",
  "dungeon",
  "friends",
  "recruit",
  "collect",
] as const

export type Errand = (typeof ERRANDS)[number]

export type Counted = "quick" | "inn" | "donate"

export type Turns = { prices: number[]; least: number }

export type Settings = {
  chapters: number[]
  errands: Errand[]
  turns: Record<Counted, number>
  voyage_from: number
  buy_dungeons: boolean
  adb: string
  serial: string
  instance: string
  close_emulator: boolean
  language: string
}

export type Value = string | number | Message | Value[]

export type Message = { code: string; values: Record<string, Value> }

export type Entry = { day: string; time: string; message: Message }

export type State = {
  version: string
  running: boolean
  automatic: Mode[]
  openings: { chapter: number; at: string }[]
  hero_at: string
  settings: Settings
  turns: Record<Counted, Turns>
  profiles: Record<Mode, { name: string; learned: string[]; missing: string[] }>
  engine: string
  installed: boolean
  has_adb: boolean
  data_folder: string
  data_folder_lost: string
  log: Entry[]
}

export type Emulator = {
  serial: string
  name: string
  has_game: boolean
  phone: boolean
  allowed: boolean
}

type Answer<T> = { value: T; error: Message | null }

export class Refusal extends Error {
  readonly reason: Message

  constructor(reason: Message) {
    super(reason.code)
    this.reason = reason
  }
}

type Bridge = {
  state(): Promise<Answer<State>>
  start(mode: Mode): Promise<Answer<null>>
  stop(): Promise<Answer<boolean>>
  save(changes: Partial<Settings>): Promise<Answer<null>>
  automatic(mode: Mode, enabled: boolean): Promise<Answer<null>>
  detect(): Promise<Answer<Emulator[]>>
  install_adb(): Promise<Answer<string>>
  go_wireless(): Promise<Answer<string>>
  move(folder: string): Promise<Answer<string>>
  speak(language: string): Promise<Answer<null>>
  uninstall(data: boolean): Promise<Answer<null>>
  choose_folder(): Promise<Answer<string>>
  choose_file(): Promise<Answer<string>>
}

declare global {
  interface Window {
    pywebview?: { api: Bridge }
  }
}

function connected(): Promise<Bridge> {
  const { pywebview } = window
  if (pywebview?.api?.state) return Promise.resolve(pywebview.api)
  return new Promise((resolve) =>
    window.addEventListener(
      "pywebviewready",
      () => resolve(window.pywebview!.api),
      { once: true }
    )
  )
}

export async function ask<T>(
  question: (bridge: Bridge) => Promise<Answer<T>>
): Promise<T> {
  const answer = await question(await connected())
  if (answer.error) throw new Refusal(answer.error)
  return answer.value
}
