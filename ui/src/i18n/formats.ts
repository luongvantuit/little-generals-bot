import type { Formats } from "use-intl"

export const FORMATS = {
  dateTime: {
    day: { day: "numeric", month: "numeric" },
    opening: {
      weekday: "long",
      day: "numeric",
      month: "long",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    },
  },
} satisfies Formats
