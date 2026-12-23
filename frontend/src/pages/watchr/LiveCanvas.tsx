import { Bell, Camera, Timer, Users } from "lucide-react";
import { useDashboardStore } from "@/store/dashboardStore";
import { KpiCard } from "./components/DashboardUI";
import { HistoryChart, IncidentList, LiveVideo, Panel, PeopleTable } from "./components/Panels";

export default function LiveCanvas() {
  const { data } = useDashboardStore();
  const camerasOnline = data.cameras.filter((c) => c.status === "online").length;
  return (
    <div className="dashboard-grid min-h-screen">
      <KpiCard className="col-3" title="People in view" value={data.people_count} icon={Users} />
      <KpiCard className="col-3" title="Items to review" value={data.incidents.length} icon={Bell} accent={data.incidents.length > 0} />
      <KpiCard className="col-3" title="Cameras online" value={`${data.engine_online ? camerasOnline : 0}/${data.cameras.length}`} icon={Camera} />
      <KpiCard className="col-3" title="Time per frame" value={data.engine_online && data.process_ms ? `${Math.round(data.process_ms)} ms` : "–"} icon={Timer} />

      <Panel className="col-8" title="Live camera"><LiveVideo /></Panel>
      <Panel className="col-4" title="Latest incidents" note="Rule-based flags. Check the clip before acting.">
        <IncidentList limit={6} />
      </Panel>

      <Panel className="col-6" title="People tracked now"><PeopleTable /></Panel>
      <Panel className="col-6" title="People in view, last 5 minutes">
        <HistoryChart field="people" name="People" color="var(--accent)" />
      </Panel>
    </div>
  );
}
