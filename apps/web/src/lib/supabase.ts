import { createClient } from "@supabase/supabase-js";
import { TEST_SITE } from "./site";

// Sign-in only. All data goes through our API.
export const supabase = createClient(
  TEST_SITE ? "https://accounts-are-off.invalid" : process.env.NEXT_PUBLIC_SUPABASE_URL!,
  TEST_SITE ? "none" : process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!,
  { auth: { detectSessionInUrl: false } },
);
