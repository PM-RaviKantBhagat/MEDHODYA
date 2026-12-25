"use client";

import { useState } from "react";
import type { useAction } from "@/lib/use-action";

/** A value that is asked for once, and again if that failed. */
export function useLoaded<T>(ask: () => Promise<T>, action: ReturnType<typeof useAction>): [T | null, () => void] {
  const [value, setValue] = useState<T | null>(null);
  return [value, () => void action.run(async () => setValue(await ask()))];
}
