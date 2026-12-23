import { Flame, Gauge, Wind } from "lucide-react";
import { useDashboardStore } from "@/store/dashboardStore";
import { KpiCard } from "./components/DashboardUI";
import { HistoryChart, IncidentList, LiveVideo, Panel } from "./components/Panels";

export default function SafetySentinel() {
  const { data } = useDashboardStore();
  const word = (on: boolean) => (!data.engine_online ? "–" : on ? "Check" : "Clear");
  return (
    <div className="dashboard-grid min-h-screen">
      <KpiCard className="col-4" title="Fire" value={word(data.fire)} icon={Flame} accent={data.fire} />
      <KpiCard className="col-4" title="Smoke" value={word(data.smoke)} icon={Wind} accent={data.smoke} />
      <KpiCard className="col-4" title="Fire cue score" value={data.engine_online ? data.fire_score.toFixed(2) : "–"} icon={Gauge} />
      <Panel className="col-8" title="Live camera"><LiveVideo /></Panel>
      <Panel className="col-4" title="Fire and smoke flags"><IncidentList types={["FIRE", "SMOKE"]} /></Panel>
      <Panel className="col-12" title="Fire cue score, last 5 minutes"
        note="Combines colour, flicker and edge rules. It has not been tested for accuracy and does not replace a smoke alarm.">
        <HistoryChart field="fire_score" name="Score" color="var(--negative)" max={1} />
      </Panel>
    </div>
  );
}
