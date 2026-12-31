const LINE = /^(\S+) (\d\d:\d\d:\d\d)\S* (.*)$/
const STEP = /^play: (.+), (\d+) fights, (\d+) losses$/

export type Entry = { day: string; time: string; text: string; failed: boolean }

export function readLog(lines: string[]) {
  const entries: Entry[] = []
  let step: { fights: string; losses: string } | undefined
  for (const line of lines) {
    const [, day = "", time = "", text = line] = LINE.exec(line) ?? []
    const found = STEP.exec(text)
    if (found) {
      step = { fights: found[2], losses: found[3] }
      continue
    }
    const failed = /^(failed|unexpected)/.test(text)
    entries.push({ day, time, text, failed })
  }
  return { entries, step }
}
