/** The colour of the sky, for decoration only. Every position shown as a fact comes from the engine. */
export type Phase = "night" | "dawn" | "day" | "dusk";
export const UJJAIN = { latitude: 23.1793, longitude: 75.7849, timezone: "Asia/Kolkata" };

type Spot = { latitude: number; longitude: number };
const RAD = Math.PI / 180;

/** Rough height of the Sun in degrees, and its hour angle (negative before noon). */
export function sunAt(utc: Date, { latitude, longitude }: Spot) {
  const day = (utc.getTime() - Date.UTC(utc.getUTCFullYear(), 0, 1)) / 86_400_000;
  const tilt = -23.44 * Math.cos((RAD * 360 * (day + 10)) / 365.25);
  const hours = utc.getUTCHours() + utc.getUTCMinutes() / 60 + longitude / 15;
  const hourAngle = ((((hours - 12) % 24) + 36) % 24 - 12) * 15;
  const height =
    Math.asin(
      Math.sin(latitude * RAD) * Math.sin(tilt * RAD) +
        Math.cos(latitude * RAD) * Math.cos(tilt * RAD) * Math.cos(hourAngle * RAD),
    ) / RAD;
  return { height, hourAngle };
}

export function phaseAt(utc: Date, spot: Spot): Phase {
  const { height, hourAngle } = sunAt(utc, spot);
  if (height > 9) return "day";
  if (height < -10) return "night";
  return hourAngle < 0 ? "dawn" : "dusk";
}

/** What a clock in this time zone shows at this moment, as if it were UTC. */
function clockAt(utc: Date, timeZone: string): number {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric",
  }).formatToParts(utc);
  const get = (type: string) => Number(parts.find((p) => p.type === type)?.value);
  return Date.UTC(get("year"), get("month") - 1, get("day"), get("hour"), get("minute"));
}

/** A local clock time as a moment. Good enough to colour the sky; the engine does its own conversion. */
export function momentOf(clock: number, timeZone: string): Date {
  return new Date(clock - (clockAt(new Date(clock), timeZone) - clock));
}

export function clockIn(timeZone: string): { date: string; time: string } {
  const iso = new Date(clockAt(new Date(), timeZone)).toISOString();
  return { date: iso.slice(0, 10), time: iso.slice(11, 16) };
}
