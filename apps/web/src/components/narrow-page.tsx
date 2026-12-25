import type { ReactNode } from "react";

export function NarrowPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="page pt-12">
      <div className="narrow flex flex-col gap-6">
        <h1 className="text-4xl">{title}</h1>
        {children}
      </div>
    </div>
  );
}
