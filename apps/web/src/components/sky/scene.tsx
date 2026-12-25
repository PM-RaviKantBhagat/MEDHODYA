"use client";

import { useSyncExternalStore, type ReactNode } from "react";
import { phaseAt, UJJAIN, type Phase } from "@/lib/sky";

const PHASES: Phase[] = ["night", "dawn", "day", "dusk"];

// The same scattering on the server and in the browser.
const STARS = Array.from({ length: 110 }, (_, i) => {
  const at = (n: number) => ((i + 1) * n) % 1;
  return { x: Math.round(at(0.6180339) * 1440), y: Math.round(at(0.7548776) ** 1.4 * 640), r: i % 9 === 0 ? 1.7 : i % 3 === 0 ? 1.1 : 0.7, twinkles: i % 6 === 0 };
});

const subscribe = (changed: () => void) => {
  const timer = setInterval(changed, 60_000);
  return () => clearInterval(timer);
};
export const usePhaseNow = (): Phase =>
  useSyncExternalStore(subscribe, () => phaseAt(new Date(), UJJAIN), () => "night");

function Layers({ phase }: { phase: Phase }) {
  return (
    <>
      {PHASES.map((p) => (
        <div key={p} className={`sky-layer sky-${p}`} data-on={p === phase || undefined} />
      ))}
      <svg className="sky-stars" data-phase={phase} viewBox="0 0 1440 640" preserveAspectRatio="xMidYMin slice">
        {STARS.map((s, i) => (
          <circle key={i} cx={s.x} cy={s.y} r={s.r} className={s.twinkles ? "twinkle" : undefined} style={s.twinkles ? { animationDelay: `${i % 7}s` } : undefined} />
        ))}
      </svg>
    </>
  );
}

/** The Samrat Yantra, the great sundial. Its ramp rises at 23 degrees, the latitude of Ujjain. */
export function Samrat({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 200 80" aria-hidden="true">
      <path
        fillRule="evenodd"
        d="M30 80V77H36V74.5L150 26V15h-3l8.5-8 8.5 8h-3V80ZM76 80V72a5 5 0 0 1 10 0V80ZM96 80V66a6 6 0 0 1 12 0V80ZM119 80V58a7 7 0 0 1 14 0V80ZM153 26v-9h5v9Z"
      />
      <path d="M50 38A60 60 0 0 0 73 66M57 36A54 54 0 0 0 80 62M196 44A52 52 0 0 1 160 79M190 42A46 46 0 0 1 160 73" fill="none" stroke="currentColor" strokeWidth="2.5" />
    </svg>
  );
}

function Horizon() {
  return (
    <svg className="sky-horizon" viewBox="0 0 1440 120" aria-hidden="true">
      <path d="M0 120V104Q180 90 360 103T720 106T1080 101T1440 106V120Z" />
      {/* Rama Yantra: an open drum of pillars. */}
      <path d="M70 108V52h132v56ZM70 46h132v4H70Z" />
      {Array.from({ length: 7 }, (_, i) => (
        <path key={i} className="sky-gap" d={`M${78 + i * 17.5} 98V72a5.5 5.5 0 0 1 11 0V98Z`} />
      ))}
      <path d="M222 108V84h26v24ZM219 84l16-12 16 12Z" />
      <path d="M1376 110V88h40v22ZM1372 88h48v-4h-48Z" />
    </svg>
  );
}

/** Sky above, ground below. The colours follow the hour; the page continues on the ground. */
export function Scene({ phase, children, instrument, className = "" }: {
  phase?: Phase | null;
  children: ReactNode;
  instrument?: boolean;
  className?: string;
}) {
  const now = usePhaseNow();
  return (
    <div className={`scene ${className}`}>
      <div className="sky" aria-hidden="true">
        <Layers phase={phase ?? now} />
        <Horizon />
        {instrument && <Samrat className="sky-instrument" />}
      </div>
      {children}
    </div>
  );
}

/** A small window on the sky at a clock time, so that a mix-up of AM and PM can be seen at once. */
export function SkyWindow({ phase, sun, label }: { phase: Phase; sun: { height: number; hourAngle: number }; label: string }) {
  return (
    <div className="sky-window">
      <Layers phase={phase} />
      <span
        className="sky-sun"
        style={{ left: `${Math.round(50 + sun.hourAngle / 2.4)}%`, bottom: `${Math.round(8 + sun.height * 0.9)}%` }}
      />
      <Samrat className="sky-window-yantra" />
      <p>{label}</p>
    </div>
  );
}
