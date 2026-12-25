import type en from "../../messages/en.json";

export type ErrorKey = keyof (typeof en)["errors"];

const FROM_SUPABASE: Record<string, ErrorKey> = {
  invalid_credentials: "invalid_credentials",
  email_not_confirmed: "email_not_confirmed",
  weak_password: "weak_password",
  same_password: "same_password",
  email_address_invalid: "email_address_invalid",
  validation_failed: "invalid_request",
  otp_expired: "link_expired",
  session_not_found: "not_signed_in",
  session_expired: "not_signed_in",
  over_request_rate_limit: "too_many_requests",
  over_email_send_rate_limit: "too_many_requests",
};

export class AppError extends Error {
  constructor(readonly key: ErrorKey) {
    super(key);
  }
}

/** Turns anything thrown or returned by Supabase or our API into a message key. */
export function errorKey(error: unknown): ErrorKey {
  if (error instanceof AppError) return error.key;
  const { code, name } = (error ?? {}) as { code?: string; name?: string };
  if (code && FROM_SUPABASE[code]) return FROM_SUPABASE[code];
  if (name === "AuthRetryableFetchError") return "network";
  return "internal_error";
}
