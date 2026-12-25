import createMiddleware from "next-intl/middleware";
import { routing } from "./i18n/routing";

// Language routing only. Access control lives in the API and the database, never here.
export default createMiddleware(routing);

export const config = { matcher: "/((?!_next|.*\\..*).*)" };
