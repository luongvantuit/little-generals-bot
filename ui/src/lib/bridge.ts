export type Mode = "sea" | "hero"

export type Settings = {
  chapters: number[]
  adb: string
  serial: string
  instance: string
  close_emulator: boolean
  language: string
}

export type State = {
  version: string
  running: boolean
  automatic: Mode[]
  openings: { chapter: number; at: string }[]
  hero_at: string
  settings: Settings
  profiles: Record<Mode, { name: string; learned: string[]; missing: string[] }>
  engine: string
  installed: boolean
  data_folder: string
  data_folder_lost: string
  log: string[]
}

export type Emulator = { serial: string; name: string; has_game: boolean }

type Answer<T> = { value: T; error: string }

type Bridge = {
  state(): Promise<Answer<State>>
  start(mode: Mode): Promise<Answer<null>>
  stop(): Promise<Answer<boolean>>
  save(changes: Partial<Settings>): Promise<Answer<null>>
  automatic(mode: Mode, enabled: boolean): Promise<Answer<null>>
  detect(): Promise<Answer<Emulator[]>>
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
  if (answer.error) throw new Error(answer.error)
  return answer.value
}
