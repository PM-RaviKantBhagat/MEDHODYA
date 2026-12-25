/** The page our emails link to. It must also be on the allowed list in Supabase Auth. */
export const confirmUrl = (locale: string) => `${window.location.origin}/${locale}/auth/confirm`;
