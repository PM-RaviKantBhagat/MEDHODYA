export const FEATURES = ["kundli", "marriage", "career", "panchang", "muhurat", "library", "companion"] as const;
export type Feature = (typeof FEATURES)[number];
