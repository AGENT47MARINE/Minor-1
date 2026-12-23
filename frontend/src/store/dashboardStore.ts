import { create } from "zustand";

export const API_BASE = `${import.meta.env.VITE_API_URL ?? "http://127.0.0.1:5050"}/api`;

export interface Person {
  id: number;
  confidence: number;
  zone: string | null;
  dwell: number;
  score: number;
  flagged: boolean;
  hiding?: number | null;
}

export interface Incident {
  id: number;
  type: "POSSIBLE_HIDING" | "SUSPICIOUS_BEHAVIOUR" | "FIRE" | "SMOKE";
  time: number;
  score?: number;
  signals?: string[];
  clip?: string;
}

export interface Summary {
  engine_online: boolean;
  people: Person[];
  people_count: number;
  fire: boolean;
  smoke: boolean;
  fire_score: number;
  process_ms: number | null;
  cameras: { id: number; status: string }[];
  total_ids: number;
  ids_by_hour: { hour: string; count: number }[];
  zones: { zone: string; now: number; visitors: number; avg_seconds: number }[];
  history: { t: number; people: number; fire_score: number }[];
  incidents: Incident[];
}

const EMPTY: Summary = {
  engine_online: false, people: [], people_count: 0, fire: false, smoke: false,
  fire_score: 0, process_ms: null, cameras: [], total_ids: 0, ids_by_hour: [],
  zones: [], history: [], incidents: [],
};

interface DashboardStore {
  data: Summary;
  backendOnline: boolean;
  poll: () => Promise<void>;
}

export const useDashboardStore = create<DashboardStore>((set) => ({
  data: EMPTY,
  backendOnline: false,
  poll: async () => {
    try {
      const res = await fetch(`${API_BASE}/summary`, { signal: AbortSignal.timeout(3000) });
      if (!res.ok) throw new Error(String(res.status));
      set({ data: await res.json(), backendOnline: true });
    } catch {
      set((s) => ({ backendOnline: false, data: { ...s.data, engine_online: false } }));
    }
  },
}));

export const INCIDENT_NAMES: Record<Incident["type"], string> = {
  POSSIBLE_HIDING: "Possibly hiding an item",
  SUSPICIOUS_BEHAVIOUR: "Behaviour to review",
  FIRE: "Possible fire",
  SMOKE: "Possible smoke",
};

export const pretty = (s: string) => s.replace(/_/g, " ");
export const clock = (t: number) => new Date(t * 1000).toLocaleTimeString();
