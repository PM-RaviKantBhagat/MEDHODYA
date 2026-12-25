import { createClient } from "@supabase/supabase-js";

// Sign-in only. All data goes through our API.
export const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!,
  { auth: { detectSessionInUrl: false } },
);
