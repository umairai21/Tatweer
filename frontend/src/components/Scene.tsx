import { useId } from "react";

/** Illustrations: the Liwa dunes, date palms, and a palm whose root zone shows today's water. */

type Pt = [number, number];

// Fronds as curves from the crown: [bend, tip].
const FRONDS: [Pt, Pt][] = [
  [[-30, -46], [-66, 8]], [[30, -46], [66, 8]],
  [[-34, -24], [-52, 40]], [[34, -24], [52, 40]],
  [[-22, -58], [-58, -34]], [[22, -58], [58, -34]],
  [[-8, -46], [-30, -68]], [[8, -46], [30, -68]],
  [[-16, -8], [-26, 48]], [[16, -8], [26, 48]],
  [[0, -40], [2, -76]],
];

/** One frond as a single path: the midrib, then leaflets along both sides. */
function frond([c, e]: [Pt, Pt]): string {
  const n = 15;
  let d = `M0 0Q${c} ${e}`;
  for (let i = 2; i <= n; i++) {
    const t = i / n;
    const x = 2 * t * (1 - t) * c[0] + t * t * e[0];
    const y = 2 * t * (1 - t) * c[1] + t * t * e[1];
    const dir = Math.atan2((1 - t) * c[1] + t * (e[1] - c[1]), (1 - t) * c[0] + t * (e[0] - c[0]));
    const len = 17 * Math.sin(Math.PI * (0.16 + 0.76 * t));
    for (const side of [-0.75, 0.75]) {
      d += `M${x.toFixed(1)} ${y.toFixed(1)}l${(len * Math.cos(dir + side)).toFixed(1)} ${(len * Math.sin(dir + side) + 2).toFixed(1)}`;
    }
  }
  return d;
}
const FROND_PATHS = FRONDS.map(frond);
const GREENS = ["#1f5c41", "#2c7050", "#4f8650"];

/** A date palm standing with its base at (x, y). */
function Palm({ x, y, scale = 1 }: { x: number; y: number; scale?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${scale})`} strokeLinecap="round" fill="none">
      <path d="M-7 2C-5-30-6-62-3-92h6c2 30 0 62 5 94z" fill="#8a5f3a" />
      <path
        d="M-5.5-8l6 5 6-5M-5.5-22l5.5 5 6-5M-5.5-36l5.5 5 5-5M-5-50l5 5 5-5M-4.5-64l4.5 5 4.5-5M-4-78l4 5 4-5"
        stroke="#5f3d22"
        strokeWidth="1.6"
      />
      <g transform="translate(0 -92)">
        {FROND_PATHS.map((d, i) => <path key={d} d={d} stroke={GREENS[i % 3]} strokeWidth="2" />)}
        {[-13, 13].map((dx) => (
          <g key={dx}>
            <path d={`M0 0Q${dx * 0.9} 0 ${dx} 12`} stroke="#d9962b" strokeWidth="1.6" />
            {[[0, 13], [-4, 18], [4, 18], [0, 23], [-3, 28], [3, 28]].map(([ox, oy]) => (
              <ellipse key={`${ox},${oy}`} cx={dx + ox} cy={oy} rx="2.7" ry="3.7" fill={ox ? "#b5642a" : "#d9962b"} />
            ))}
          </g>
        ))}
      </g>
    </g>
  );
}

/** The sky and far dunes shared by both pictures. Wider than any card, so it can be cropped. */
function Dunes({ id, ground }: { id: string; ground: number }) {
  return (
    <>
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#f3d9a4" />
          <stop offset="1" stopColor="#fbf0d9" />
        </linearGradient>
      </defs>
      <rect width="720" height={ground + 4} fill={`url(#${id})`} />
      <circle cx="458" cy={ground - 96} r="24" fill="#fff8e6" />
      <path d={`M0 ${ground - 34}C90 ${ground - 92} 170 ${ground - 70} 250 ${ground - 34}S420 ${ground - 88} 530 ${ground - 46}s130-10 190-34V${ground + 4}H0z`} fill="#ecc88e" />
      <path d={`M0 ${ground - 8}C110 ${ground - 52} 210 ${ground - 22} 330 ${ground - 6}S560 ${ground - 60} 720 ${ground - 22}V${ground + 4}H0z`} fill="#dfb070" />
    </>
  );
}

/** A palm with its root zone cut open. The water stands at today's advice; the dashed
 * line is the farm's usual amount. */
export function PalmGauge({ advice, usual, adviceLabel, usualLabel, label }: {
  advice: number;
  usual: number;
  adviceLabel: string;
  usualLabel: string;
  label: string;
}) {
  const id = useId();
  const GROUND = 176, FULL = 92; // full = the larger of the two amounts
  const top = (v: number) => GROUND + 14 + FULL * (1 - v / Math.max(advice, usual, 1));
  const [w, u] = [top(advice), top(usual)];
  const text = { fontSize: 15, fontWeight: 600, stroke: "#4b3220", strokeWidth: 4, paintOrder: "stroke" as const };
  return (
    <svg viewBox="180 0 360 290" preserveAspectRatio="xMidYMid slice" className="block h-full w-full" role="img" aria-label={label} direction="ltr">
      <Dunes id={`${id}s`} ground={GROUND} />
      <defs>
        <clipPath id={`${id}c`}><rect y={GROUND} width="720" height="120" /></clipPath>
        <linearGradient id={`${id}w`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#3ba0ad" />
          <stop offset="1" stopColor="#15626d" />
        </linearGradient>
      </defs>
      <rect y={GROUND} width="720" height="120" fill="#7d5537" />
      <g clipPath={`url(#${id}c)`}>
        <path
          className="water-level"
          d={`M0 ${w}${"q15-6 30 0t30 0".repeat(12)}V330H0z`}
          fill={`url(#${id}w)`}
          opacity="0.92"
        />
        <g stroke="#e9cfa4" strokeWidth="2.2" fill="none" strokeLinecap="round" opacity=".85">
          <path d="M360 176c-1 26 2 50-2 82M358 182c-16 14-34 18-44 44M362 182c16 14 36 16 48 40M356 190c-8 20-22 34-24 58M364 190c8 20 22 32 26 60M352 180c-26 6-48 4-66 20M368 180c26 6 50 2 70 18" />
        </g>
      </g>
      <path d={`M0 ${GROUND - 3}q180-8 360 0t360 0v9H0z`} fill="#c98f52" />
      <Palm x={360} y={GROUND + 2} scale={0.92} />
      <path d={`M196 ${u}H524`} stroke="#fff3d6" strokeWidth="2" strokeDasharray="2 7" strokeLinecap="round" />
      <text x="474" y={u + 18} textAnchor="end" fill="#fff3d6" {...text}>{usualLabel}</text>
      <text x="246" y={Math.min(w + 22, 282)} fill="#ffffff" {...text} stroke="#15626d">{adviceLabel}</text>
    </svg>
  );
}

/** Decorative: palms and an irrigation channel in front of the dunes. */
export function Oasis({ className = "" }: { className?: string }) {
  const id = useId();
  return (
    <svg viewBox="0 0 720 300" preserveAspectRatio="xMidYMax slice" className={`block w-full ${className}`} aria-hidden>
      <rect width="720" height="300" fill="#f3d9a4" />
      <Dunes id={id} ground={210} />
      <path d="M0 204c160-18 300 8 440-2s200-8 280 2v96H0z" fill="#cf9c5c" />
      <Palm x={96} y={226} scale={0.82} />
      <Palm x={250} y={218} scale={0.62} />
      <Palm x={606} y={236} scale={1.18} />
      <Palm x={452} y={216} scale={0.56} />
      <path d="M346 208c-10 30-70 46-128 92h206c-30-40-60-60-58-92z" fill="#8a5f3a" />
      <path d="M350 208c-6 32-62 48-112 92h166c-28-40-54-60-50-92z" fill="#2a8c99" />
      <path d="M340 236c8 4 16 4 24 0M312 258c14 6 34 6 52 0M280 284c24 8 60 8 94 0" stroke="#a6dbe0" strokeWidth="2.5" fill="none" strokeLinecap="round" />
    </svg>
  );
}
