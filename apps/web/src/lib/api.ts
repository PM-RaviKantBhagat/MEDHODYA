import { AppError, type ErrorKey } from "./errors";
import { supabase } from "./supabase";
import type { Locale } from "@/i18n/routing";

export type Purpose = "terms" | "adult_declaration" | "birth_data_storage" | "ai_processing" | "saved_preferences";
export type Me = {
  id: string;
  email: string | null;
  display_name: string | null;
  preferred_language: Locale;
  consents_needed: Purpose[];
};
export type Consents = {
  notice_version: string;
  needed: Purpose[];
  history: { purpose: Purpose; granted: boolean; notice_version: string; created_at: string }[];
};

async function call(method: string, path: string, body?: unknown): Promise<Response> {
  const { data } = await supabase.auth.getSession();
  if (!data.session) throw new AppError("not_signed_in");
  let response: Response;
  try {
    response = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/api/v1${path}`, {
      method,
      headers: {
        Authorization: `Bearer ${data.session.access_token}`,
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new AppError("network");
  }
  if (response.ok) return response;
  const problem = (await response.json().catch(() => null)) as { error?: { code?: ErrorKey } } | null;
  if (response.status === 401) await supabase.auth.signOut({ scope: "local" });
  throw new AppError(problem?.error?.code ?? "service_unavailable");
}

export const api = {
  me: async (): Promise<Me> => (await call("GET", "/me")).json(),
  updateMe: async (changes: { display_name?: string; preferred_language?: Locale }): Promise<Me> =>
    (await call("PATCH", "/me", changes)).json(),
  deleteMe: async (): Promise<void> => void (await call("DELETE", "/me")),
  export: async (): Promise<Blob> => (await call("GET", "/me/export")).blob(),
  consents: async (): Promise<Consents> => (await call("GET", "/me/consents")).json(),
  agree: async (purposes: Purpose[], noticeVersion: string, language: Locale): Promise<Consents> =>
    (
      await call("POST", "/me/consents", {
        purposes,
        granted: true,
        notice_version: noticeVersion,
        notice_language: language,
      })
    ).json(),
};
