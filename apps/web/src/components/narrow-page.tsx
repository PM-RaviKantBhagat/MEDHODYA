import type { ReactNode } from "react";
import { Scene } from "./sky/scene";

export function NarrowPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <>
      <Scene instrument>
        <div className="page scene-title">
          <h1 className="max-w-[14ch]">{title}</h1>
        </div>
      </Scene>
      <div className="page pt-10">
        <div className="narrow flex flex-col gap-6">{children}</div>
      </div>
    </>
  );
}
