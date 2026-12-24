import { ReactNode, useEffect, useState } from "react";
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { API_BASE, clock, EXPERIMENTAL, Incident, INCIDENT_NAMES, Person, pretty, useDashboardStore } from "@/store/dashboardStore";
import { BaseCard } from "./DashboardUI";

export function Panel({ title, note, className, children }: {
  title: string; note?: string; className?: string; children: ReactNode;
}) {
  return (
    <BaseCard className={className}>
      <h2 className="card-title">{title}</h2>
      {note && <p className="mt-1 text-xs text-[var(--text-muted)]">{note}</p>}
      <div className="mt-4">{children}</div>
    </BaseCard>
  );
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="py-8 text-center text-sm text-[var(--text-muted)]">{children}</p>;
}

export function LiveVideo() {
  const online = useDashboardStore((s) => s.data.engine_online);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => { if (online) setAttempt((n) => n + 1); }, [online]);
  return (
    <div className="flex aspect-video w-full items-center justify-center overflow-hidden rounded-xl bg-black">
      {online ? (
        <img
          key={attempt}
          src={`${API_BASE}/video?n=${attempt}`}
          alt="Live camera view with detected people outlined"
          className="h-full w-full object-contain"
          onError={() => setTimeout(() => setAttempt((n) => n + 1), 1000)}
        />
      ) : (
        <p className="px-6 text-center text-sm text-[var(--text-muted)]">
          The AI engine is not running. Start it with start_watchr.bat.
        </p>
      )}
    </div>
  );
}

export function HistoryChart({ field, name, color, max }: {
  field: "people" | "fire_score"; name: string; color: string; max?: number;
}) {
  const history = useDashboardStore((s) => s.data.history);
  if (history.length < 2) return <Empty>No data yet.</Empty>;
  return (
    <div className="h-56">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={history} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
          <XAxis dataKey="t" tickFormatter={clock} minTickGap={60} tick={{ fill: "var(--text-muted)", fontSize: 11 }} />
          <YAxis allowDecimals={max === 1} domain={[0, max ?? "auto"]} tick={{ fill: "var(--text-muted)", fontSize: 11 }} />
          <Tooltip
            labelFormatter={(t) => clock(Number(t))}
            contentStyle={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8 }}
          />
          <Area dataKey={field} name={name} type="stepAfter" stroke={color} fill={color} fillOpacity={0.15} isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function IncidentList({ types, limit }: { types?: Incident["type"][]; limit?: number }) {
  const incidents = useDashboardStore((s) => s.data.incidents);
  const rows = incidents.filter((i) => !types || types.includes(i.type)).slice(0, limit);
  if (rows.length === 0) return <Empty>Nothing to review.</Empty>;
  return (
    <ul className="divide-y divide-[var(--border)]">
      {rows.map((i) => (
        <li key={i.id} className="flex items-start justify-between gap-4 py-3">
          <div>
            <p className="text-sm font-semibold text-[var(--text-primary)]">{INCIDENT_NAMES[i.type] ?? pretty(i.type)}</p>
            <p className="mt-0.5 text-xs text-[var(--text-muted)]">
              {clock(i.time)}
              {i.score !== undefined && ` · score ${i.score.toFixed(2)}`}
              {i.signals && ` · ${i.signals.map(pretty).join(", ")}`}
            </p>
          </div>
          {i.clip && (
            <a href={`${API_BASE}/evidence/${encodeURIComponent(i.clip)}`} target="_blank" rel="noreferrer"
              className="flex-shrink-0 text-xs font-semibold text-[var(--accent)] underline-offset-4 hover:underline">
              Watch clip
            </a>
          )}
        </li>
      ))}
    </ul>
  );
}

/** Actions the model thinks are happening, such as "hiding? 89%". */
const seen = (actions: Person["actions"]) => Object.entries(actions ?? {}).filter(([, c]) => c >= 0.5);
const describe = ([name, c]: [string, number]) =>
  `${name}? ${Math.round(c * 100)}%${EXPERIMENTAL.includes(name) ? " (experimental)" : ""}`;

export function PeopleTable() {
  const people = useDashboardStore((s) => s.data.people);
  if (people.length === 0) return <Empty>No one in view.</Empty>;
  return (
    <table className="w-full text-left text-sm">
      <thead className="text-xs text-[var(--text-muted)]">
        <tr>{["Person", "YOLO confidence", "Zone", "Time in zone", "Action", "Rule score"].map((h) => <th key={h} className="pb-2 font-medium">{h}</th>)}</tr>
      </thead>
      <tbody className="tabular-nums">
        {people.map((p) => (
          <tr key={p.id} className="border-t border-[var(--border)]">
            <td className="py-2 font-semibold">#{p.id}</td>
            <td>{Math.round(p.confidence * 100)}%</td>
            <td>{p.zone ? pretty(p.zone) : "–"}</td>
            <td>{p.zone ? `${Math.round(p.dwell)}s` : "–"}</td>
            <td style={{ color: seen(p.actions).some(([name]) => !EXPERIMENTAL.includes(name)) ? "var(--negative)" : undefined }}>
              {p.actions == null ? "not judged yet" : seen(p.actions).map(describe).join(", ") || "normal"}
            </td>
            <td style={{ color: p.flagged ? "var(--negative)" : undefined }}>
              {p.score.toFixed(2)}{p.flagged && " · review"}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
