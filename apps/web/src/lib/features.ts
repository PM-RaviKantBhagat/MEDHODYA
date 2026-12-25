export const FEATURES = ["kundli", "marriage", "career", "lifeJourney", "panchang", "muhurat", "library", "companion"] as const;
/** Parts that are not built yet. Their pages say so. */
export const PLANNED: readonly (typeof FEATURES)[number][] = ["library", "companion"];
export type Feature = (typeof FEATURES)[number];
