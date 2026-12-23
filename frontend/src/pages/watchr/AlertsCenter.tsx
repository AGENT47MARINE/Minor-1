import { IncidentList, Panel } from "./components/Panels";

export default function AlertsCenter() {
  return (
    <div className="dashboard-grid min-h-screen">
      <Panel className="col-12" title="All incidents" note="Newest first. Kept until the backend restarts.">
        <IncidentList />
      </Panel>
    </div>
  );
}
