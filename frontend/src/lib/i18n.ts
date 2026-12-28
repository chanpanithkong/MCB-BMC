import km from "@/lib/locales/km.json";

/** Built in. Languages published under Locale packs join them after sign-in (FR-131). */
export const LANGUAGES: { code: string; name: string }[] = [
  { code: "en", name: "English" },
  { code: "km", name: "ខ្មែរ" },
];

export type Lang = string;
export type Direction = "ltr" | "rtl";

const KM = km as Record<string, string>;
let current: Lang = "en";
let zone: string | undefined;
let pack: Record<string, string> = {};

const KM_MONTHS = ["មករា", "កុម្ភៈ", "មីនា", "មេសា", "ឧសភា", "មិថុនា", "កក្កដា", "សីហា", "កញ្ញា", "តុលា", "វិច្ឆិកា", "ធ្នូ"];
const KM_DAYS = ["អាទិត្យ", "ចន្ទ", "អង្គារ", "ពុធ", "ព្រហស្បតិ៍", "សុក្រ", "សៅរ៍"];

/** All times on the screens are those of the authority, wherever the reader sits. */
export function setZone(z: string | undefined) {
  zone = z;
}

/** Texts of a published language pack. They come before the built-in Khmer; what is missing falls back. */
export function setPack(texts: Record<string, string>) {
  pack = texts;
}

/** A calendar day or month in words. A day has no time zone, so it never moves. Khmer names are kept here because many browsers do not have them. */
export function formatDay(day: string | Date, lang: Lang = current, style: "short" | "full" | "month" | "month-year" | "date" = "short"): string {
  const d = typeof day === "string" ? new Date(`${day.slice(0, 10)}T00:00:00`) : day;
  if (lang === "km") {
    const month = KM_MONTHS[d.getMonth()];
    if (style === "month") return month;
    if (style === "month-year") return `${month} ${d.getFullYear()}`;
    if (style === "short") return `${d.getDate()} ${month}`;
    if (style === "date") return `${d.getDate()} ${month} ${d.getFullYear()}`;
    return `${KM_DAYS[d.getDay()]} ${d.getDate()} ${month} ${d.getFullYear()}`;
  }
  if (style === "date") return `${d.getDate()} ${d.toLocaleDateString("en-US", { month: "short" })} ${d.getFullYear()}`;
  const options: Record<"short" | "full" | "month" | "month-year", Intl.DateTimeFormatOptions> = {
    month: { month: "short" },
    "month-year": { month: "long", year: "numeric" },
    short: { month: "short", day: "numeric" },
    full: { weekday: "short", month: "short", day: "numeric", year: "numeric" },
  };
  return d.toLocaleDateString("en-US", options[style]);
}

/** Year, month, day, hour and minute of an instant on the clock of the authority. */
function onTheClock(at: Date): number[] {
  const parts = new Intl.DateTimeFormat("en-US", { timeZone: zone, hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric" }).formatToParts(at);
  return ["year", "month", "day", "hour", "minute"].map((t) => Number(parts.find((p) => p.type === t)?.value));
}

const two = (n: number) => String(n).padStart(2, "0");

/** Date and time of a record, the same in every browser: "26 Dec 2026, 14:05". */
export function formatDateTime(iso: string, lang: Lang = current): string {
  const [y, m, d, h, min] = onTheClock(new Date(iso));
  return `${formatDay(`${y}-${two(m)}-${two(d)}`, lang, "date")}, ${two(h)}:${two(min)}`;
}

/** For <input type="datetime-local">: the instant on the clock of the authority. */
export function toLocalInput(iso: string): string {
  const [y, m, d, h, min] = onTheClock(new Date(iso));
  return `${y}-${two(m)}-${two(d)}T${two(h)}:${two(min)}`;
}

/** And back: what was typed is meant in the time zone of the authority. */
export function fromLocalInput(text: string): string {
  const wanted = Date.parse(`${text}:00Z`);
  let at = wanted;
  for (let i = 0; i < 2; i++) at += wanted - Date.parse(`${toLocalInput(new Date(at).toISOString())}:00Z`);
  return new Date(at).toISOString();
}

export function setCurrentLang(l: Lang, direction: Direction = "ltr") {
  current = l;
  if (typeof document !== "undefined") {
    document.documentElement.lang = l;
    document.documentElement.dir = direction;
  }
}

export function getCurrentLang(): Lang {
  return current;
}

export function translate(text: string, lang: Lang = current, vars?: Record<string, string | number | null | undefined>): string {
  let out = text;
  if (lang !== "en" && pack[text]) out = pack[text];
  else if (lang === "km") {
    const normalized = text.trim().toUpperCase().replace(/\s+/g, "_");
    out = KM[text] ?? KM[text.trim()] ?? KM[normalized] ?? text;
  }
  if (vars) out = out.replace(/\{(\w+)\}/g, (m, k) => (vars[k] ?? m) + "");
  return out;
}

export function tStatus(status: string, lang: Lang = current): string {
  const key = status.toUpperCase();
  const plain = status.replaceAll("_", " ");
  if (lang === "km" && KM[key]) return KM[key];
  return (lang !== "en" && (pack[status] || pack[plain])) || plain;
}
