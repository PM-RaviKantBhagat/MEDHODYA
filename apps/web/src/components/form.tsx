"use client";

import { useTranslations } from "next-intl";
import { useId, useState, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from "react";
import type { useAction } from "@/lib/use-action";

type Action = ReturnType<typeof useAction>;

export function Field({ label, hint, ...input }: { label: string; hint?: string } & InputHTMLAttributes<HTMLInputElement>) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="mb-1 block font-semibold">
        {label}
      </label>
      <input id={id} className="field" aria-describedby={hint ? `${id}-hint` : undefined} {...input} />
      {hint && (
        <p id={`${id}-hint`} className="mt-1 text-sm text-ink-soft">
          {hint}
        </p>
      )}
    </div>
  );
}

export function Select({ label, ...select }: { label: string } & SelectHTMLAttributes<HTMLSelectElement>) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="mb-1 block font-semibold">
        {label}
      </label>
      <select id={id} className="field" {...select} />
    </div>
  );
}

export function PasswordField({ label, isNew }: { label: string; isNew?: boolean }) {
  const t = useTranslations("form");
  const [shown, setShown] = useState(false);
  return (
    <div>
      <Field
        label={label}
        hint={isNew ? t("passwordHint") : undefined}
        name="password"
        type={shown ? "text" : "password"}
        autoComplete={isNew ? "new-password" : "current-password"}
        minLength={isNew ? 10 : undefined}
        required
      />
      <label className="mt-2 flex items-start gap-2 text-sm">
        <input type="checkbox" className="check" checked={shown} onChange={(e) => setShown(e.target.checked)} />
        {t("showPassword")}
      </label>
    </div>
  );
}

export function Problem({ action }: { action: Action }) {
  const t = useTranslations("errors");
  return (
    <div role="alert">
      {action.error && <p className="border-l-4 border-rani bg-haldi-pale px-4 py-2">{t(action.error)}</p>}
    </div>
  );
}

export function Done({ children }: { children: ReactNode }) {
  return (
    <div role="status">
      {children && <p className="border-l-4 border-leaf px-4 py-2 font-semibold text-leaf">{children}</p>}
    </div>
  );
}

export function Form({
  action,
  submit,
  onSubmit,
  children,
  quiet,
}: {
  action: Action;
  submit: string;
  onSubmit: (data: FormData) => Promise<void>;
  children?: ReactNode;
  quiet?: boolean;
}) {
  const t = useTranslations("form");
  return (
    <form
      className="flex flex-col items-start gap-5 [&>*]:w-full"
      onSubmit={(e) => {
        e.preventDefault();
        const data = new FormData(e.currentTarget);
        void action.run(() => onSubmit(data));
      }}
    >
      {children}
      <Problem action={action} />
      <div>
        <button className={`button ${quiet ? "button-quiet" : ""}`} disabled={action.busy}>
          {action.busy ? t("working") : submit}
        </button>
      </div>
    </form>
  );
}

export const text = (data: FormData, name: string) => String(data.get(name) ?? "");
