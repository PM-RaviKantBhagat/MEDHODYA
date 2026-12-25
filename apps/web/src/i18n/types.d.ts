import type { routing } from "./routing";
import type messages from "../../messages/en.json";

// A wrong or missing message key is a type error.
declare module "next-intl" {
  interface AppConfig {
    Locale: (typeof routing.locales)[number];
    Messages: typeof messages;
  }
}
