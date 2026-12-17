// Thin typed client for the backend API. Shapes mirror backend/app/schemas.py.

export const API_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";

export type IrrigationType = "drip" | "bubbler" | "flood";

export interface FarmContact {
  farm_name: string;
  contact_name: string;
  phone: string | null;
  lat: number;
  lon: number;
}

export interface FarmCreate extends FarmContact {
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
  consent_transfer: boolean;
}

export interface Farm extends FarmContact {
  token: string;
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
  pump_cost_aed_month: number | null;
  aed_saved_week: number | null;
  aed_saved_total: number | null;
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

// Long enough for the free API server to wake up (about 50 seconds).
const TIMEOUT_MS = 70_000;
export type LoadSize = "small" | "medium" | "large";

export interface Pickup {
  id: number;
  preferred_date: string;
  scheduled_date: string | null;
  load_size: LoadSize;
  note: string | null;
  status: "requested" | "scheduled" | "collected" | "cancelled";
}

export interface AdminPickup extends Pickup {
  farm_name: string;
  contact_name: string;
  phone: string;
  lat: number;
  lon: number;
}

export interface Ripeness {
  stage: string;
  confidence: "low" | "medium" | "high";
  mixed: boolean;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function send(path: string, init: RequestInit = {}): Promise<Response> {
  let res: Response;
  try {
    res = await fetch(API_URL + path, {
      ...init,
      signal: AbortSignal.timeout(TIMEOUT_MS),
      // For file uploads the browser must set its own Content-Type.
      headers: { ...(init.body instanceof FormData ? {} : { "Content-Type": "application/json" }), ...(init.headers ?? {}) },
    });
  } catch {
    throw new ApiError(0, "network");
  }
  if (!res.ok) throw new ApiError(res.status, res.statusText);
  return res;
}

const req = async <T>(path: string, init?: RequestInit): Promise<T> => (await send(path, init)).json();

const json = (body: unknown): RequestInit => ({ method: "POST", body: JSON.stringify(body) });
const admin = (pw: string): RequestInit => ({ headers: { "X-Admin-Password": pw } });

export const api = {
  createFarm: (body: FarmCreate) => req<Farm>("/api/farms", json(body)),
  farm: (t: string) => req<Farm>(`/api/farms/${t}`),
  correctFarm: (t: string, body: FarmContact) => req<Farm>(`/api/farms/${t}`, { method: "PATCH", body: JSON.stringify(body) }),
  setPumpCost: (t: string, aed: number | null) =>
    req<unknown>(`/api/farms/${t}/pump-cost`, { method: "PUT", body: JSON.stringify({ aed_per_month: aed }) }),
  deleteFarm: (t: string) => send(`/api/farms/${t}`, { method: "DELETE" }),
  exportFarm: (t: string) => req<unknown>(`/api/farms/${t}/export`),
  today: (t: string) => req<Today>(`/api/farms/${t}/today`),
  logDone: (t: string, body: { actual_litres_per_palm?: number; actual_minutes_per_palm?: number }) =>
    req<{ date: string; actual_litres_per_palm: number }>(`/api/farms/${t}/logs`, json(body)),
  readings: (t: string) => req<{ readings: Reading[]; ec_warning: boolean }>(`/api/farms/${t}/readings`),
  addReading: (t: string, body: { ec_well: number; ec_ro?: number | null; ec_brine?: number | null }) =>
    req<Reading>(`/api/farms/${t}/readings`, json(body)),
  results: (t: string) => req<Results>(`/api/farms/${t}/results`),
  pickups: (t: string) => req<Pickup[]>(`/api/farms/${t}/pickups`),
  bookPickup: (t: string, body: { preferred_date: string; load_size: LoadSize; phone: string; note: string | null }) =>
    req<Pickup>(`/api/farms/${t}/pickups`, json(body)),
  cancelPickup: (t: string, id: number) => req<Pickup>(`/api/farms/${t}/pickups/${id}/cancel`, { method: "POST" }),
  ripenessStatus: () => req<{ photo_enabled: boolean }>("/api/ripeness/status"),
  checkRipeness: (t: string, photo: Blob) => {
    const body = new FormData();
    body.append("photo", photo, "dates.jpg");
    return req<Ripeness>(`/api/farms/${t}/ripeness`, { method: "POST", body });
  },
  adminPickups: (pw: string) => req<AdminPickup[]>("/api/admin/pickups", admin(pw)),
  updatePickup: (pw: string, id: number, body: { status: string; scheduled_date: string | null }) =>
    req<AdminPickup>(`/api/admin/pickups/${id}`, { ...admin(pw), method: "PATCH", body: JSON.stringify(body) }),
  adminFarms: (pw: string) => req<AdminFarmRow[]>("/api/admin/farms", admin(pw)),
  adminCsv: async (pw: string, anonymize: boolean) =>
    (await send(`/api/admin/export.csv?anonymize=${anonymize}`, admin(pw))).blob(),
};
