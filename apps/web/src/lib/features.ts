export const FEATURES = ["kundli", "marriage", "career", "panchang", "muhurat", "library", "companion"] as const;
/** Parts that are not built yet. Their pages say so. */
export const PLANNED: readonly (typeof FEATURES)[number][] = FEATURES.filter((f) => f !== "kundli" && f !== "panchang");
export type Feature = (typeof FEATURES)[number];
