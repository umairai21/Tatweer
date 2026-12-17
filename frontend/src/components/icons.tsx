/** Icons drawn for this app: one line weight, with a light fill in the same colour. */

type Props = { className?: string };

function Icon({ className = "h-6 w-6", children }: Props & { children: React.ReactNode }) {
  return (
    <svg
      viewBox="0 0 24 24"
      className={`shrink-0 ${className}`}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
    >
      {children}
    </svg>
  );
}

const tint = { fill: "currentColor", fillOpacity: 0.16 };
const DROP = "M12 2.8c3.6 4.2 6.3 7.5 6.3 11.2a6.3 6.3 0 0 1-12.6 0c0-3.7 2.7-7 6.3-11.2z";

/** A drop with a palm leaf inside. */
export const WaterIcon = (p: Props) => (
  <Icon {...p}>
    <path d={DROP} {...tint} />
    <path d="M12 17.6V9.4M12 12.2 9.6 10.8M12 12.2l2.4-1.4M12 15l-2.8-1.6M12 15l2.8-1.6" />
  </Icon>
);

/** Salt crystals with a drop of well water. */
export const SaltIcon = (p: Props) => (
  <Icon {...p}>
    <path d="m9 9.2 5.6 3.1v6.1L9 21.5l-5.6-3.1v-6.1z" {...tint} />
    <path d="m3.4 12.3 5.6 3 5.6-3M9 15.3v6.2" />
    <path d="M17.8 2.6c1.6 1.9 2.7 3.3 2.7 4.9a2.7 2.7 0 0 1-5.4 0c0-1.6 1.1-3 2.7-4.9z" {...tint} />
  </Icon>
);

/** A farm water tank with the level going down. */
export const TankIcon = (p: Props) => (
  <Icon {...p}>
    <path d="M4 5v13.2C4 19.7 7.6 21 12 21s8-1.3 8-2.8V5" />
    <ellipse cx="12" cy="5" rx="8" ry="2.4" />
    <path d="M4 14.4c1.3-.9 2.7-.9 4 0s2.7.9 4 0 2.7-.9 4 0 2.7.9 4 0v3.8C20 19.7 16.4 21 12 21s-8-1.3-8-2.8z" {...tint} stroke="none" />
    <path d="M4 14.4c1.3-.9 2.7-.9 4 0s2.7.9 4 0 2.7-.9 4 0 2.7.9 4 0M12 8.6v3.2m-1.6-1.4 1.6 1.6 1.6-1.6" />
  </Icon>
);

/** A bunch of dates. */
export const DatesIcon = (p: Props) => (
  <Icon {...p}>
    <path d="M12 2.4v6M12 5.2C9.4 5.2 7 6.6 6.4 9M12 5.2c2.6 0 5 1.4 5.6 3.8" />
    <ellipse cx="6.2" cy="12.2" rx="2.3" ry="3.2" {...tint} />
    <ellipse cx="17.8" cy="12.2" rx="2.3" ry="3.2" {...tint} />
    <ellipse cx="12" cy="11.8" rx="2.3" ry="3.2" {...tint} />
    <ellipse cx="9.1" cy="18" rx="2.3" ry="3.2" {...tint} />
    <ellipse cx="14.9" cy="18" rx="2.3" ry="3.2" {...tint} />
  </Icon>
);

/** One cut palm frond. */
export const FrondIcon = (p: Props) => (
  <Icon {...p}>
    <path d="M3 21C6.2 13.6 11.6 7.2 20.8 3.2" />
    <path d="M6.2 15.4 3.4 12M8.8 11.9 6.4 7.8M12 8.9l-1.6-4.4M15.6 6 15 2.6M6.2 15.4l4.6.8M8.8 11.9l5.2 1.4M12 8.9l5.4 1.3M15.6 6l4.8.8" />
  </Icon>
);

export const DripIcon = (p: Props) => (
  <Icon {...p}>
    <path d="M2.5 5.5h19M7 5.5v3M17 5.5v3" />
    <path d="M7 11c1.5 1.8 2.4 3 2.4 4.3a2.4 2.4 0 0 1-4.8 0C4.6 14 5.5 12.8 7 11z" {...tint} />
    <path d="M17 14c1.5 1.8 2.4 3 2.4 4.3a2.4 2.4 0 0 1-4.8 0c0-1.3.9-2.5 2.4-4.3z" {...tint} />
  </Icon>
);

export const BubblerIcon = (p: Props) => (
  <Icon {...p}>
    <path d="M12 21v-9M9.5 21h5" />
    <path d="M12 9.5C10.5 5.5 6 5 4 9.5M12 9.5c1.5-4 6-4.5 8 0M12 8V3.5" />
    <circle cx="4.2" cy="13.5" r="1.3" {...tint} />
    <circle cx="19.8" cy="13.5" r="1.3" {...tint} />
  </Icon>
);

export const FloodIcon = (p: Props) => (
  <Icon {...p}>
    <path d="M3 8.5h3.5L9 17h6l2.5-8.5H21" />
    <path d="M7.2 11h9.6L15 17H9z" {...tint} stroke="none" />
    <path d="M7.2 11.2c1.2-.8 2-.8 3.2 0s2 .8 3.2 0 2-.8 3.2 0" />
  </Icon>
);

const HALF_CROWN = "M32 27C33 14 41 3 53 3 44.5 8.5 38.5 16 32 27zM32 27C39 12 55 8 62.5 23 54 16 43 17.5 32 27zM32 27C41 17.5 56 21 58 42 52 30.5 43 26.5 32 27z";

/** The app's mark: a date palm whose trunk runs down into a drop of water. */
export const PalmMark = ({ className = "h-11 w-11" }: Props) => (
  <svg viewBox="1 -2 62 62" className={`shrink-0 ${className}`} fill="#e8c88f" aria-hidden>
    <path d={HALF_CROWN} />
    <path d={HALF_CROWN} transform="translate(64) scale(-1 1)" />
    <path d="M31.2 27C31 38 25.5 41.5 25.5 49a6.5 6.5 0 0 0 13 0C38.5 41.5 33 38 32.8 27z" />
  </svg>
);

const FRUIT = "M16 9c5.6 0 9 6 9 15s-3.8 17-9 17S7 33 7 24 10.4 9 16 9z";
const STAGE_LOOK: Record<string, { skin: string; shade: string; tip?: string }[]> = {
  kimri: [{ skin: "#7ba24a", shade: "#5b8035" }],
  khalal: [{ skin: "#e8b63c", shade: "#c98f1d" }, { skin: "#c0392b", shade: "#932a1f" }],
  rutab: [{ skin: "#d9a441", shade: "#b57a26", tip: "#7a4320" }],
  tamr: [{ skin: "#5a3019", shade: "#3b1e0f" }],
};

/** The date fruit at one ripeness stage. */
export function DateFruit({ stage, className = "h-20" }: { stage: string; className?: string }) {
  const fruits = STAGE_LOOK[stage];
  return (
    <svg viewBox={`0 0 ${fruits.length * 26 + 6} 46`} className={`shrink-0 ${className}`} aria-hidden>
      {fruits.map((f, i) => (
        <g key={f.skin} transform={`translate(${i * 26} 0)`}>
          <path d="M16 9V2" stroke="#8a7a4c" strokeWidth="2" strokeLinecap="round" />
          <path d={FRUIT} fill={f.skin} />
          {f.tip && <path d="M7 23c3-2.5 6 1.5 9-.5s6-2 9 0c0 10-4 18.5-9 18.5S7 33 7 23z" fill={f.tip} />}
          <path d="M19.5 10.2C23 12.5 25 17.6 25 24c0 9-3.8 17-9 17 4-3.5 6-9.5 6-17 0-6-.8-10.5-2.5-13.8z" fill={f.tip ?? f.shade} opacity=".55" />
          {stage === "tamr" ? (
            <path d="M11.5 17c1.5 5-.8 9 .8 16M16 14c-1.4 6 1.6 12 0 21M20 17.5c-1.2 5 1 9-.8 14.5" stroke="#8a5633" strokeWidth="1.1" fill="none" strokeLinecap="round" />
          ) : (
            <path d="M11.3 16c-1 2.6-1.3 5.2-1.1 8" stroke="#fff" strokeOpacity=".55" strokeWidth="1.8" fill="none" strokeLinecap="round" />
          )}
          <path d="M11 10.5c1.5-2.6 8.5-2.6 10 0-1.6 1-3.2.6-5 1.6-1.8-1-3.4-.6-5-1.6z" fill="#c9a24d" />
        </g>
      ))}
    </svg>
  );
}
