import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { WatchrShell } from "./components/watchr/WatchrShell";
import NotFound from "./pages/NotFound";
import AlertsCenter from "./pages/watchr/AlertsCenter";
import CustomerAnalytics from "./pages/watchr/CustomerAnalytics";
import LiveCanvas from "./pages/watchr/LiveCanvas";
import SafetySentinel from "./pages/watchr/SafetySentinel";
import ThreatMonitor from "./pages/watchr/ThreatMonitor";

const App = () => (
  <BrowserRouter>
    <Routes>
      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="/dashboard" element={<WatchrShell><LiveCanvas /></WatchrShell>} />
      <Route path="/dashboard/threat-monitor" element={<WatchrShell><ThreatMonitor /></WatchrShell>} />
      <Route path="/dashboard/safety" element={<WatchrShell><SafetySentinel /></WatchrShell>} />
      <Route path="/dashboard/customer-analytics" element={<WatchrShell><CustomerAnalytics /></WatchrShell>} />
      <Route path="/dashboard/alerts" element={<WatchrShell><AlertsCenter /></WatchrShell>} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  </BrowserRouter>
);

export default App;
