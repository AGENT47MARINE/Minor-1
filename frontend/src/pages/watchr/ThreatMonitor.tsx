import { IncidentList, LiveVideo, Panel, PeopleTable } from "./components/Panels";

const SIGNALS = [
  ["Skipped billing", 0.35, "Went from a shelf to the exit without stopping at billing"],
  ["Confidence drop", 0.2, "YOLO became less sure of the person at the shelf"],
  ["Shelf visit", 0.15, "Stood at a shelf for at least a second"],
  ["Crouched", 0.15, "The person's box became much shorter at the shelf"],
  ["Rushed exit", 0.15, "Moved much faster after leaving the shelf"],
] as const;

export default function ThreatMonitor() {
  return (
    <div className="dashboard-grid min-h-screen">
      <Panel className="col-8" title="Live camera"><LiveVideo /></Panel>
      <Panel className="col-4" title="Behaviour to review"><IncidentList types={["POSSIBLE_HIDING", "POSSIBLE_THROWING", "SUSPICIOUS_BEHAVIOUR"]} /></Panel>
      <Panel className="col-6" title="People tracked now"
        note="Eating is experimental: it is shown here but never raises an alert, because it often mistakes reading a product for eating."><PeopleTable /></Panel>
      <Panel className="col-6" title="How the rule score works"
        note="Separate from the trained action model: these are hand-written zone rules. Someone is flagged at 0.50 or more, and only if they skipped billing.">
        <dl className="space-y-3 text-sm">
          {SIGNALS.map(([name, weight, what]) => (
            <div key={name} className="flex gap-4">
              <dt className="w-32 flex-shrink-0 font-semibold">{name}</dt>
              <dd className="flex-1 text-[var(--text-muted)]">{what}</dd>
              <dd className="tabular-nums">+{weight.toFixed(2)}</dd>
            </div>
          ))}
        </dl>
      </Panel>
    </div>
  );
}
