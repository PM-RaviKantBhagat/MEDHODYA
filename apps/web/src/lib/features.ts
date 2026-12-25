export const FEATURES = ["kundli", "marriage", "career", "life-journey", "reports", "panchang", "muhurat", "library", "companion"] as const;
/** Parts that are not built yet. Their pages say so. */
export const PLANNED: readonly (typeof FEATURES)[number][] = [];
export type Feature = (typeof FEATURES)[number];
