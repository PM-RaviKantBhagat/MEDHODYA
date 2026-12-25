"use client";

import { useState } from "react";
import { errorKey, type ErrorKey } from "./errors";

/** Runs one async action at a time and keeps its error as a message key. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ErrorKey | null>(null);
  async function run(action: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (problem) {
      setError(errorKey(problem));
    } finally {
      setBusy(false);
    }
  }
  return { busy, error, run };
}

/** Supabase returns errors instead of throwing them. */
export async function must<T extends { error: unknown }>(result: Promise<T>): Promise<T> {
  const settled = await result;
  if (settled.error) throw settled.error;
  return settled;
}
