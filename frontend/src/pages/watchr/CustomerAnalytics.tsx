import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { pretty, useDashboardStore } from "@/store/dashboardStore";
import { Empty, HistoryChart, Panel } from "./components/Panels";

export default function CustomerAnalytics() {
  const { data } = useDashboardStore();
  return (
    <div className="dashboard-grid min-h-screen">
      <Panel className="col-6" title={`People tracked by hour (${data.total_ids} in total)`}
        note="Counts tracking numbers. Someone who leaves and returns may be counted again.">
        {data.ids_by_hour.length === 0 ? <Empty>No data yet.</Empty> : (
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.ids_by_hour} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                <XAxis dataKey="hour" tick={{ fill: "var(--text-muted)", fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fill: "var(--text-muted)", fontSize: 11 }} />
                <Tooltip cursor={{ fill: "rgba(255,255,255,0.05)" }} contentStyle={{ background: "var(--bg-card)", border: "1px solid var(--border)", borderRadius: 8 }} />
                <Bar dataKey="count" name="People" fill="var(--accent)" radius={[4, 4, 0, 0]} maxBarSize={48} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </Panel>
      <Panel className="col-6" title="People in view, last 5 minutes">
        <HistoryChart field="people" name="People" color="var(--accent)" />
      </Panel>
      <Panel className="col-12" title="Zones">
        {data.zones.length === 0 ? (
          <Empty>No zone visits yet. Draw zones by starting the engine with --calibrate.</Empty>
        ) : (
          <table className="w-full text-left text-sm">
            <thead className="text-xs text-[var(--text-muted)]">
              <tr>{["Zone", "In zone now", "Visitors", "Average time"].map((h) => <th key={h} className="pb-2 font-medium">{h}</th>)}</tr>
            </thead>
            <tbody className="tabular-nums">
              {data.zones.map((z) => (
                <tr key={z.zone} className="border-t border-[var(--border)]">
                  <td className="py-2 font-semibold">{pretty(z.zone)}</td>
                  <td>{z.now}</td><td>{z.visitors}</td><td>{z.avg_seconds}s</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}
