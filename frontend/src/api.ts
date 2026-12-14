// Thin typed client for the backend API. Shapes mirror backend/app/schemas.py.

export const API_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";

export type IrrigationType = "drip" | "bubbler" | "flood";

export interface FarmCreate {
  farm_name: string;
  contact_name: string;
  phone?: string | null;
  lat: number;
  lon: number;
  palms: number;
  irrigation_type: IrrigationType;
  flow_lpm?: number | null;
  spacing_m: number;
  has_ro: boolean;
  ro_output_lph?: number | null;
  baseline_value: number;
  baseline_unit: "litres" | "minutes";
  language: "en" | "ar";
  consent: boolean;
}

export interface Farm {
  token: string;
  farm_name: string;
  contact_name: string;
  palms: number;
  irrigation_type: IrrigationType;
  flow_lpm: number | null;
  has_ro: boolean;
  baseline_litres_per_palm: number;
  start_date: string;
}

export interface Today {
  date: string;
  litres_per_palm: number;
  minutes_per_palm: number | null;
  farm_total_litres: number;
  baseline_litres_per_palm: number;
  need_litres_per_palm: number;
  ro_percent: number | null;
  well_percent: number | null;
  ro_litres_per_palm: number | null;
  brine_avoided_litres_farm: number | null;
  reasons: string[];
  notes: string[];
  weather_source: string;
  et0_mm: number;
  logged_litres_per_palm: number | null;
  config_version: string;
}

export interface Reading {
  date: string;
  ec_well: number;
  ec_ro: number | null;
  ec_brine: number | null;
}

export interface Results {
  days_active: number;
  days_logged: number;
  litres_saved_week: number;
  litres_saved_total: number;
  ro_hours_total: number | null;
  brine_avoided_total_l: number | null;
  latest_ec_well: number | null;
  ec_warning: boolean;
}

export interface AdminFarmRow {
  code: string;
  farm_name: string;
  token: string;
  palms: number;
  has_ro: boolean;
  days_active: number;
  days_logged: number;
  litres_saved_total: number;
  latest_ec_well: number | null;
  ec_warning: boolean;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function req<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(API_URL + path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init.headers ?? {}) },
    });
  } catch {
    throw new ApiError(0, "network");
  }
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const body = await res.json();
      msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, msg);
  }
  return res.json() as Promise<T>;
}

const json = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });
const admin = (pw: string): RequestInit => ({ headers: { "X-Admin-Password": pw } });

export const api = {
  createFarm: (body: FarmCreate) => req<Farm>("/api/farms", json(body)),
  farm: (t: string) => req<Farm>(`/api/farms/${t}`),
  today: (t: string) => req<Today>(`/api/farms/${t}/today`),
  logDone: (t: string, body: { actual_litres_per_palm?: number; actual_minutes_per_palm?: number }) =>
    req<{ date: string; actual_litres_per_palm: number }>(`/api/farms/${t}/logs`, json(body)),
  readings: (t: string) => req<{ readings: Reading[]; ec_warning: boolean }>(`/api/farms/${t}/readings`),
  addReading: (t: string, body: { ec_well: number; ec_ro?: number | null; ec_brine?: number | null }) =>
    req<Reading>(`/api/farms/${t}/readings`, json(body)),
  results: (t: string) => req<Results>(`/api/farms/${t}/results`),
  adminFarms: (pw: string) => req<AdminFarmRow[]>("/api/admin/farms", admin(pw)),
  async adminCsv(pw: string, anonymize: boolean): Promise<Blob> {
    const res = await fetch(`${API_URL}/api/admin/export.csv?anonymize=${anonymize}`, admin(pw));
    if (!res.ok) throw new ApiError(res.status, res.statusText);
    return res.blob();
  },
};
