import type messages from "./messages/en.json"
import type { FORMATS } from "./src/i18n/formats"
import type { Locale } from "./src/i18n/locale"

declare module "use-intl" {
  interface AppConfig {
    Formats: typeof FORMATS
    Locale: Locale
    Messages: typeof messages
  }
}
