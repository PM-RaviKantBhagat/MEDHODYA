"use client";

import type { Session } from "@supabase/supabase-js";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useRouter } from "@/i18n/navigation";
import { api } from "./api";
import { supabase } from "./supabase";

type State = { status: "loading" | "signedOut" } | { status: "signedIn"; session: Session };

const SessionContext = createContext<State>({ status: "loading" });
export const useSession = () => useContext(SessionContext);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>({ status: "loading" });
  useEffect(() => {
    const { data } = supabase.auth.onAuthStateChange((_event, session) =>
      setState(session ? { status: "signedIn", session } : { status: "signedOut" }),
    );
    return () => data.subscription.unsubscribe();
  }, []);
  return <SessionContext value={state}>{children}</SessionContext>;
}

/** Where to go once signed in: the agreement page if it is still needed, in the account's language. */
export function useContinue() {
  const router = useRouter();
  return async () => {
    const me = await api.me();
    router.replace(me.consents_needed.length ? "/welcome" : "/settings", { locale: me.preferred_language });
  };
}
