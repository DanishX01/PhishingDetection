import React from "react";
import {
  LayoutDashboard,
  SearchCheck,
  QrCode,
  History,
  BarChart3,
  Info,
  Shield,
  Menu,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  { id: "dashboard", label: "Home Dashboard", icon: LayoutDashboard },
  { id: "scanner", label: "URL Scanner", icon: SearchCheck },
  { id: "qr", label: "QR Code Scanner", icon: QrCode },
  { id: "history", label: "Detection History", icon: History },
  { id: "analytics", label: "Analytics Dashboard", icon: BarChart3 },
  { id: "about", label: "About Project", icon: Info },
];

export default function Sidebar({ activePage, onNavigate, mobileOpen, setMobileOpen, health }) {
  const navContent = (
    <div className="flex h-full flex-col justify-between bg-[#090f1d] p-4 border-r border-slate-800/80">
      <div>
        <div className="mb-8 flex items-center gap-3 px-2 pt-1">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-cyan-400 shadow-lg shadow-cyan-500/20">
            <Shield className="h-6 w-6 text-slate-950" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-white">PhishGuard AI</h1>
            <p className="text-[11px] text-cyan-400">ML & Threat Intel</p>
          </div>
        </div>

        <nav className="space-y-1.5">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const isActive = activePage === id;
            return (
              <button
                key={id}
                onClick={() => {
                  onNavigate(id);
                  setMobileOpen(false);
                }}
                className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-150 ${
                  isActive
                    ? "bg-gradient-to-r from-blue-600/25 to-cyan-500/15 text-cyan-300 border border-cyan-500/30 shadow-sm"
                    : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-100"
                }`}
              >
                <Icon className={`h-4 w-4 ${isActive ? "text-cyan-400" : "text-slate-400"}`} />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-3 text-xs">
        <div className="flex items-center justify-between">
          <span className="text-slate-400">Backend API</span>
          <span
            className={`flex items-center gap-1.5 font-medium ${
              health?.status === "healthy" ? "text-emerald-400" : "text-amber-400"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                health?.status === "healthy" ? "bg-emerald-400" : "bg-amber-400"
              }`}
            />
            {health?.status === "healthy" ? "Online" : "Checking"}
          </span>
        </div>
        <p className="mt-1 text-[11px] text-slate-500">
          Model: {health?.model_loaded ? "Loaded" : "Pending"}
        </p>
      </div>
    </div>
  );

  return (
    <>
      {/* Mobile Header */}
      <div className="flex items-center justify-between border-b border-slate-800 bg-[#090f1d] px-4 py-3 lg:hidden">
        <div className="flex items-center gap-2.5">
          <Shield className="h-6 w-6 text-cyan-400" />
          <span className="font-bold text-white">PhishGuard AI</span>
        </div>
        <button
          onClick={() => setMobileOpen(!mobileOpen)}
          className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800"
          aria-label="Toggle Menu"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{navContent}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">{navContent}</div>
          <div
            className="flex-1 bg-black/60 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      )}
    </>
  );
}
