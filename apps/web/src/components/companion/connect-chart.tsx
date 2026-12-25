"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { BirthForm } from "@/components/kundli/birth-form";
import { usePlaceName } from "@/components/kundli/place-field";
import { device, type Profile } from "@/lib/device";
import { AppError } from "@/lib/errors";
import { useAction } from "@/lib/use-action";

/** Birth details, with a clear yes before they are used, and a separate one before they stay on the device. */
export function ConnectChart({ onDone }: { onDone: (profile: Profile) => void }) {
  const t = useTranslations("companion.chart");
  const action = useAction();
  const [agreed, setAgreed] = useState(false);
  const [keep, setKeep] = useState(false);
  return (
    <div className="flex flex-col gap-6">
      <p>{t("why")}</p>
      <div className="flex flex-col gap-3">
        <label className="flex items-start gap-3">
          <input type="checkbox" className="check" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
          <span>{t("agree")}</span>
        </label>
        <label className="flex items-start gap-3">
          <input type="checkbox" className="check" checked={keep} onChange={(e) => setKeep(e.target.checked)} />
          <span>{t("keep")}</span>
        </label>
      </div>
      <BirthForm
        action={action}
        submitLabel={t("connect")}
        onPhase={() => {}}
        onSubmit={async ({ birth, place }) => {
          if (!agreed) throw new AppError("consent_required");
          device.connect({ birth, place }, keep);
          onDone({ birth, place });
        }}
      />
    </div>
  );
}

export function ConnectDialog({ open, onClose, onDone }: { open: boolean; onClose: () => void; onDone: (profile: Profile) => void }) {
  const t = useTranslations("companion.chart");
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (open) dialog.current?.showModal();
    else dialog.current?.close();
  }, [open]);
  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="connect-title" className="dialog">
      <div className="flex items-start justify-between gap-4">
        <h2 id="connect-title" className="text-2xl">
          {t("title")}
        </h2>
        <button type="button" className="link" onClick={onClose}>
          {t("close")}
        </button>
      </div>
      <div className="mt-4">{open && <ConnectChart onDone={onDone} />}</div>
    </dialog>
  );
}

export function useBirthLine() {
  const t = useTranslations("kundli");
  const locale = useLocale();
  const placeName = usePlaceName();
  return ({ birth, place }: Profile) => {
    const [y, m, d] = birth.birth_date.split("-").map(Number) as [number, number, number];
    const [h, min] = (birth.local_time ?? "0:0").split(":").map(Number) as [number, number];
    const at = new Date(Date.UTC(y, m - 1, d, h, min));
    const format = (options: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: "UTC", ...options }).format(at);
    const line = birth.accuracy === "exact" ? "bornAt" : birth.accuracy === "approximate" ? "bornRoughly" : "bornUnknown";
    return t(line, { date: format({ dateStyle: "medium" }), time: format({ timeStyle: "short" }), place: placeName(place) });
  };
}
