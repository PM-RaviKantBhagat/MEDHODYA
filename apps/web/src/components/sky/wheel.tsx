"use client";

import { useTranslations } from "next-intl";
import { useMemo } from "react";
import { PLANETS, type Chart, type Planet, type Position } from "@/lib/api";
import { Graha } from "./graha";
import { Samrat } from "./scene";

export type Picked = Planet | "lagna";

const ORBITS = [136, 98, 62];
const ROOM = 58; // how far apart two drawings must be to be read, on the wheel's scale of 400
const round = (n: number) => Math.round(n * 100) / 100;

const longitude = (p: Position) => (p.sign === null || p.degree === null ? null : (p.sign - 1) * 30 + p.degree);

/** East is on the left. A sign rises there, climbs, and sets on the right. */
function spot(rising: number, at: number, radius: number) {
  const angle = ((rising - at) * Math.PI) / 180;
  return { x: round(200 - radius * Math.cos(angle)), y: round(200 - radius * Math.sin(angle)) };
}

export const isUp = (chart: Chart, planet: Planet): boolean | null => {
  const [rising, at] = [chart.ascendant && longitude(chart.ascendant), longitude(chart.planets[planet])];
  return rising === null || at === null ? null : (rising - at + 360) % 360 < 180;
};

export function moonAhead(chart: Chart): number | undefined {
  const [sun, moon] = [longitude(chart.planets.sun), longitude(chart.planets.moon)];
  return sun === null || moon === null ? undefined : (moon - sun + 360) % 360;
}

/**
 * Chooses an orbit for each planet so that they can all be read. The angle is the real one and is
 * never moved: crowded planets only step inwards.
 */
function place(chart: Chart, rising: number) {
  const all = PLANETS.flatMap((planet) => {
    const at = longitude(chart.planets[planet]);
    return at === null ? [] : [{ planet, at, spots: ORBITS.map((radius) => spot(rising, at, radius)) }];
  });
  let best = { cost: Infinity, orbits: [] as number[] };
  function tryNext(orbits: number[], cost: number) {
    if (cost >= best.cost) return;
    const next = all[orbits.length];
    if (!next) return void (best = { cost, orbits });
    next.spots.forEach((point, orbit) => {
      const crowding = orbits.reduce((sum, other, i) => {
        const p = all[i]!.spots[other]!;
        // Names are wider than they are tall, so neighbours side by side need more room.
        return sum + Math.max(0, 1 - Math.hypot((p.x - point.x) / 1.25, p.y - point.y) / ROOM) ** 2;
      }, 0);
      tryNext([...orbits, orbit], cost + crowding + orbit * 0.002);
    });
  }
  tryNext([], 0);
  return all.map(({ planet, at, spots }, i) => ({ planet, at, ...spots[best.orbits[i]!]! }));
}

/** The zodiac as it stood, with the horizon across the middle. Without a Lagna there is no horizon to draw. */
export function Wheel({ chart, picked, onPick, label }: {
  chart: Chart | null;
  picked: Picked;
  onPick: (planet: Picked) => void;
  label: string;
}) {
  const t = useTranslations();
  const signs = t.raw("kundli.signs") as string[];
  const rising = chart?.ascendant ? longitude(chart.ascendant) : null;
  const placed = useMemo(() => (chart && rising !== null ? place(chart, rising) : []), [chart, rising]);
  return (
    <div className="wheel" role="group" aria-label={label} data-ready={rising !== null || undefined}>
      <Samrat className="wheel-yantra" />
      <svg viewBox="0 0 400 400" className="wheel-ring" aria-hidden="true">
        <circle cx="200" cy="200" r="180" className="wheel-band" />
        {rising !== null && (
          <g className="wheel-turn">
            {signs.map((name, i) => {
              const [edge, middle] = [spot(rising, i * 30, 196), spot(rising, i * 30 + 15, 180)];
              const inner = spot(rising, i * 30, 164);
              const angle = Math.atan2(middle.y - 200, middle.x - 200) / (Math.PI / 180) + 90;
              const upright = angle > 90 && angle < 270 ? angle + 180 : angle;
              return (
                <g key={name}>
                  <path d={`M${inner.x} ${inner.y}L${edge.x} ${edge.y}`} />
                  <text x={middle.x} y={middle.y} dy=".34em" transform={`rotate(${round(upright)} ${middle.x} ${middle.y})`}>
                    {name}
                  </text>
                </g>
              );
            })}
            {Array.from({ length: 27 }, (_, i) => {
              const [a, b] = [spot(rising, (i * 40) / 3, 164), spot(rising, (i * 40) / 3, 159)];
              return <path key={i} d={`M${a.x} ${a.y}L${b.x} ${b.y}`} />;
            })}
          </g>
        )}
        <path className="wheel-horizon" d="M0 200H400" />
      </svg>
      {chart && rising !== null && (
        <>
          <svg viewBox="0 0 400 400" className="wheel-ring" aria-hidden="true">
            {placed.map(({ planet, at, x, y }) => {
              const end = spot(rising, at, 164);
              return <path key={planet} className="wheel-thread" data-on={picked === planet || undefined} d={`M${x} ${y}L${end.x} ${end.y}`} />;
            })}
          </svg>
          {placed.map(({ planet, x, y }, i) => (
            <button
              key={planet}
              type="button"
              className="wheel-graha"
              style={{ left: `${round(x / 4)}%`, top: `${round(y / 4)}%`, animationDelay: `${250 + i * 70}ms` }}
              aria-pressed={picked === planet}
              data-up={isUp(chart, planet) || undefined}
              onClick={() => onPick(planet)}
            >
              <Graha planet={planet} moonAhead={moonAhead(chart)} />
              <span>{t(`kundli.planets.${planet}`)}</span>
            </button>
          ))}
          <button type="button" className="wheel-lagna" aria-pressed={picked === "lagna"} onClick={() => onPick("lagna")}>
            {t("kundli.lagna")}
          </button>
        </>
      )}
    </div>
  );
}
