import type { Planet } from "@/lib/api";

/** The lit part of a Moon of radius 15, from how far it is ahead of the Sun. */
function litPart(ahead: number): string {
  const waxing = ahead <= 180;
  const k = Math.cos((ahead * Math.PI) / 180);
  return `M0 -15A15 15 0 0 ${waxing ? 1 : 0} 0 15A${Math.abs(k * 15).toFixed(2)} 15 0 0 ${waxing === k > 0 ? 0 : 1} 0 -15Z`;
}

const RAYS = Array.from({ length: 12 }, (_, i) => i * 30);

/** A drawing of a graha. The Moon shows its true phase when it is known. */
export function Graha({ planet, moonAhead = 100 }: { planet: Planet; moonAhead?: number }) {
  return (
    <svg className={`graha graha-${planet}`} viewBox="-22 -22 44 44" aria-hidden="true">
      {planet === "sun" && (
        <>
          <g fill="#ff9d2e">
            {RAYS.map((a, i) => (
              <path key={a} transform={`rotate(${a})`} d={i % 2 ? "M-2.5 -14L0 -19 2.5 -14Z" : "M-3 -14Q-3 -18 0 -22 3 -18 3 -14Z"} />
            ))}
          </g>
          <circle r="13" fill="#ffc928" />
          <circle r="9.5" fill="none" stroke="#e8791a" strokeWidth="1.2" />
        </>
      )}
      {planet === "moon" && (
        <>
          <circle r="15" fill="#54507e" />
          <path d={litPart(moonAhead)} fill="#fdf6e0" />
          <g fill="#8f86a8" opacity=".35">
            <circle cx="4" cy="-5" r="2.6" />
            <circle cx="7" cy="4" r="1.8" />
            <circle cx="-4" cy="5" r="3" />
          </g>
        </>
      )}
      {planet === "mars" && (
        <>
          <circle r="12" fill="#e2432f" />
          <path d="M-11.4 -3.7Q-3 1 4 -3T11.9 -1A12 12 0 0 1 10 6.6Q2 3 -4 6T-11.7 2.6Z" fill="#a62226" />
        </>
      )}
      {planet === "mercury" && (
        <>
          <circle r="10" fill="#35b27c" />
          <path d="M-9.6 2.8Q0 -4 9.9 1A10 10 0 0 1 -9.6 2.8Z" fill="#1c7f58" />
        </>
      )}
      {planet === "jupiter" && (
        <>
          <circle r="16" fill="#f7c65b" />
          <path d="M-15.4 -4.3H15.4A16 16 0 0 0 13.9 -8H-13.9ZM-15.7 3H15.7A16 16 0 0 1 14.8 6H-14.8ZM-12.5 10H12.5A16 16 0 0 1 10.6 12H-10.6Z" fill="#c9772f" />
          <ellipse cx="6" cy="4.5" rx="4" ry="2.3" fill="#a8412a" />
        </>
      )}
      {planet === "venus" && (
        <>
          <circle r="12" fill="#ffd9ec" />
          <path d="M-12 0Q-4 -6 3 -2T12 0A12 12 0 0 1 -12 0Z" fill="#f3a6cb" />
        </>
      )}
      {planet === "saturn" && (
        <g transform="rotate(-18)">
          <circle r="11" fill="#5b7be0" />
          <path d="M-11 0A11 11 0 0 0 11 0Z" fill="#3a55b0" />
          <ellipse rx="20" ry="5.5" fill="none" stroke="#c9d3ff" strokeWidth="2.4" strokeDasharray="42 100" strokeDashoffset="0" />
          <path d="M-11 0A11 11 0 0 1 11 0Z" fill="#5b7be0" />
        </g>
      )}
      {/* The two nodes have no body: a dark disc that covers, and a trailing one. */}
      {planet === "rahu" && (
        <>
          <circle r="13" fill="#17091f" stroke="#b79ac4" strokeWidth="1.6" />
          <path d="M-13 0A13 13 0 0 1 4 -12.4 17 17 0 0 0 -9 9.4 13 13 0 0 1 -13 0Z" fill="#8d6aa0" />
        </>
      )}
      {planet === "ketu" && (
        <>
          <path d="M-6 -9Q8 -16 20 -14 10 -9 19 -3 8 -3 16 7 4 4 4 9Z" fill="#c08a5a" />
          <circle cx="-4" r="10" fill="#6e4630" stroke="#e7c39d" strokeWidth="1.4" />
        </>
      )}
    </svg>
  );
}
