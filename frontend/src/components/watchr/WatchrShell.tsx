import { ReactNode, useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { BarChart3, Bell, Flame, LayoutGrid, ShieldAlert } from "lucide-react";
import { useDashboardStore } from "@/store/dashboardStore";

interface WatchrShellProps {
  children: ReactNode;
}

const SIDEBAR_LINKS = [
  {
    icon: <LayoutGrid className="w-4 h-4" />,
    path: "/dashboard",
    label: "Overview",
  },
  {
    icon: <ShieldAlert className="w-4 h-4" />,
    path: "/dashboard/threat-monitor",
    label: "Behaviour",
  },
  {
    icon: <Flame className="w-4 h-4" />,
    path: "/dashboard/safety",
    label: "Fire and smoke",
  },
  {
    icon: <BarChart3 className="w-4 h-4" />,
    path: "/dashboard/customer-analytics",
    label: "Analytics",
  },
  {
    icon: <Bell className="w-4 h-4" />,
    path: "/dashboard/alerts",
    label: "Incidents",
  },
];

function WatchrLogo() {
  return (
    <Link to="/dashboard" className="flex items-center gap-3 overflow-hidden mr-4">
      <div className="relative w-9 h-9 flex-shrink-0">
        <div className="w-9 h-9 rounded-xl bg-[var(--accent)] text-black flex items-center justify-center shadow-[0_0_20px_rgba(198,241,53,0.3)]">
          <span className="text-xl font-black font-display tracking-tighter select-none">W</span>
        </div>
      </div>
      <div className="flex flex-col justify-center gap-1">
        <p className="text-sm font-black font-display tracking-[0.2em] text-[var(--text-primary)] leading-none">WATCHR</p>
      </div>
    </Link>
  );
}

function NavItem({
  link,
  isActive,
}: {
  link: (typeof SIDEBAR_LINKS)[0];
  isActive: boolean;
}) {
  return (
    <Link
      to={link.path}
      className={`relative flex items-center gap-2 px-4 py-2.5 rounded-full transition-all duration-200 whitespace-nowrap
        ${isActive
          ? "bg-[color-mix(in_srgb,var(--accent)_15%,transparent)] text-[var(--accent)]"
          : "bg-[color-mix(in_srgb,var(--bg-base)_50%,transparent)] text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[color-mix(in_srgb,white_5%,transparent)]"
        }`}
    >
      <span className="flex-shrink-0">{link.icon}</span>
      <span className="text-xs font-bold tracking-wide">{link.label}</span>
    </Link>
  );
}



export const WatchrShell = ({ children }: WatchrShellProps) => {
  const location = useLocation();
  const { poll, backendOnline, data } = useDashboardStore();
  useEffect(() => {
    poll();
    const timer = setInterval(poll, 1000);
    return () => clearInterval(timer);
  }, [poll]);
  const status = !backendOnline ? "Backend offline" : data.engine_online ? "Live" : "Engine stopped";

  return (
    <div className="flex flex-col h-screen bg-[var(--bg-base)] text-[var(--text-primary)] overflow-hidden selection:bg-[color-mix(in_srgb,var(--accent)_30%,transparent)]">
      
      {/* TOP NAVIGATION BAR */}
      <header className="w-full flex items-center px-6 py-4 border-b border-[var(--border)] bg-[var(--bg-card)] flex-shrink-0 z-40 relative">
        <div className="flex items-center w-full">
          <WatchrLogo />
          
          <nav className="flex items-center gap-2 overflow-x-auto no-scrollbar ml-4">
            {SIDEBAR_LINKS.map((link) => {
              const isActive = location.pathname === link.path;
              return (
                <NavItem key={link.path} link={link} isActive={isActive} />
              );
            })}
          </nav>
          <span role="status" className="ml-auto flex flex-shrink-0 items-center gap-2 pl-4 text-xs font-semibold text-[var(--text-muted)]">
            <span className="h-2 w-2 rounded-full" style={{ background: status === "Live" ? "var(--positive)" : "var(--negative)" }} />
            {status}
          </span>
        </div>
      </header>

      {/* MAIN CONTENT AREA */}
      <main className="flex-1 relative overflow-auto flex flex-col min-w-0 w-full">
        <AnimatePresence mode="wait">
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.3, ease: "easeOut" }}
            className="flex-1 relative z-10 w-full h-full pb-20">
            {children}
          </motion.div>
        </AnimatePresence>
      </main>
    </div>
  );
};
