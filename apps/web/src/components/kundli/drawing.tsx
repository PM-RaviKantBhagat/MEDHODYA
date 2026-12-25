import { useTranslations } from "next-intl";
import { PLANETS, type Chart, type Division } from "@/lib/api";

export type Style = "north" | "south";
type Row = { y: number; fits: number };
type Cell = { shape: string; x: number; rows: Row[]; label: [x: number, y: number] };

// North Indian: the houses stay in place and the signs move. House 1 is the top diamond, then anticlockwise.
const diamond = (x: number, y: number): Cell => ({
  shape: `M${x} ${y - 100}l100 100l-100 100l-100 -100Z`,
  x,
  rows: [{ y: y - 4, fits: 4 }, { y: y - 28, fits: 3 }, { y: y + 20, fits: 3 }],
  label: [x, y + 62],
});
const flat = (x: number, edge: 0 | 400): Cell => {
  const y = (depth: number) => Math.abs(edge - depth);
  return {
    shape: `M${x - 100} ${edge}h200L${x} ${y(100)}Z`,
    x,
    rows: [{ y: y(20) + 6, fits: 4 }, { y: y(43) + 6, fits: 3 }, { y: y(64) + 6, fits: 2 }],
    label: [x, y(86) + 5],
  };
};
const upright = (y: number, edge: 0 | 400): Cell => ({
  shape: `M${edge} ${y - 100}v200L${Math.abs(edge - 100)} ${y}Z`,
  x: Math.abs(edge - 34),
  rows: [
    { y: y + 6, fits: 2 },
    { y: y - 17, fits: 2 },
    { y: y + 29, fits: 2 },
    { y: y - 40, fits: 1 },
    { y: y + 52, fits: 1 },
  ],
  label: [Math.abs(edge - 84), y + 6],
});
const NORTH: Cell[] = [
  diamond(200, 100), flat(100, 0), upright(100, 0), diamond(100, 200), upright(300, 0), flat(100, 400),
  diamond(200, 300), flat(300, 400), upright(300, 400), diamond(300, 200), upright(100, 400), flat(300, 0),
];

// South Indian: the signs stay in place, clockwise from Aries in the second square of the top row.
const SOUTH: Cell[] = (
  [[1, 0], [2, 0], [3, 0], [3, 1], [3, 2], [3, 3], [2, 3], [1, 3], [0, 3], [0, 2], [0, 1], [0, 0]] as const
).map(([column, row]) => {
  const [x, y] = [column * 100, row * 100];
  return {
    shape: `M${x} ${y}h100v100h-100Z`,
    x: x + 50,
    rows: [{ y: y + 64, fits: 3 }, { y: y + 42, fits: 3 }, { y: y + 86, fits: 3 }],
    label: [x + 50, y + 18],
  };
});

/** Uses as few rows as will do, starting with the roomiest, and returns them from top to bottom. */
function arrange(names: string[], rows: Row[]) {
  const used: Row[] = [];
  for (const row of rows) if (used.reduce((sum, r) => sum + r.fits, 0) < names.length) used.push(row);
  let next = 0;
  return used
    .sort((a, b) => a.y - b.y)
    .map(({ y, fits }) => ({ y, text: names.slice(next, (next += fits)).join(" ") }));
}

export function Drawing({ chart, division, style, picked }: { chart: Chart; division: Division; style: Style; picked?: number | null }) {
  const t = useTranslations("kundli");
  const signs = t.raw("signs") as string[];
  const lagna = chart.ascendant?.[division] ?? null;
  const bySign: string[][] = Array.from({ length: 12 }, () => []);
  if (lagna) bySign[lagna - 1]?.push(t("short.lagna"));
  for (const planet of PLANETS) {
    const position = chart.planets[planet];
    const sign = position[division];
    // The nodes always move backwards, so marking them would say nothing.
    const marked = position.retrograde && planet !== "rahu" && planet !== "ketu";
    if (sign) bySign[sign - 1]?.push(marked ? `(${t(`short.${planet}`)})` : t(`short.${planet}`));
  }
  const cells = (style === "north" ? NORTH : SOUTH).map((cell, i) => {
    const sign = style === "north" ? (i + (lagna ?? 1) - 1) % 12 : i;
    return { ...cell, sign, isLagna: sign + 1 === lagna, names: arrange(bySign[sign] ?? [], cell.rows) };
  });
  const title = t(`divisions.${division}`);
  return (
    <svg className={`kundli kundli-${style}`} viewBox="-2 -2 404 404" role="img" aria-label={t("drawing", { chart: title, style: t(style) })}>
      {cells.map(({ shape, sign, isLagna }) => (
        <path key={sign} d={shape} className={[isLagna && "kundli-lagna", sign + 1 === picked && "kundli-picked"].filter(Boolean).join(" ") || undefined} />
      ))}
      {cells.map(({ sign, isLagna, x, label, names }) => (
        <g key={sign} data-sign={sign + 1} className={isLagna ? "kundli-on-lagna" : undefined}>
          <text x={label[0]} y={label[1]} className="kundli-sign">
            {style === "north" ? sign + 1 : signs[sign]}
          </text>
          {names.map(({ y, text }) => (
            <text key={y} x={x} y={y} className="kundli-planet">
              {text}
            </text>
          ))}
        </g>
      ))}
      {style === "south" && (
        <text x={200} y={208} className="kundli-title">
          {title}
        </text>
      )}
    </svg>
  );
}
