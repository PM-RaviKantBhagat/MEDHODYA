"use client";

import { useTranslations } from "next-intl";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Link } from "@/i18n/navigation";
import { api, type Consents, type Me } from "@/lib/api";
import { errorKey, type ErrorKey } from "@/lib/errors";
import { useSession } from "@/lib/session";

type Loaded = { me: Me; consents: Consents; setMe: (me: Me) => void };

/** Loads the account, or says why it cannot. Convenience only: the API decides who may see what. */
export function SignedIn({ children }: { children: (loaded: Loaded) => ReactNode }) {
  const t = useTranslations();
  const { status } = useSession();
  const [loaded, setLoaded] = useState<{ me: Me; consents: Consents } | null>(null);
  const [error, setError] = useState<ErrorKey | null>(null);
  useEffect(() => {
    if (status !== "signedIn") return;
    let current = true;
    Promise.all([api.me(), api.consents()])
      .then(([me, consents]) => current && setLoaded({ me, consents }))
      .catch((problem: unknown) => current && setError(errorKey(problem)));
    return () => {
      current = false;
    };
  }, [status]);
  const setMe = useCallback((me: Me) => setLoaded((l) => l && { ...l, me }), []);

  if (status === "signedOut")
    return (
      <p>
        <Link href="/sign-in" className="link">
          {t("nav.signIn")}
        </Link>
      </p>
    );
  if (error) return <p role="alert">{t(`errors.${error}`)}</p>;
  if (!loaded) return <p role="status">{t("form.loading")}</p>;
  return children({ ...loaded, setMe });
}
