import React, { useEffect, useState } from "react";
import {
  ShieldAlert,
  ShieldCheck,
  Activity,
  AlertTriangle,
  ArrowRight,
  RefreshCw,
} from "lucide-react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import { fetchDashboardStats } from "../services/api";

const RISK_COLORS = {
  Low: "#22c55e",
  Medium: "#f59e0b",
  High: "#ef4444",
};

export default function DashboardPage({ onNavigate }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadStats = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchDashboardStats();
      setStats(data);
    } catch (err) {
      setError(err.message || "Failed to load dashboard statistics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-slate-400">
        Loading dashboard metrics...
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-red-300">
        {error}
      </div>
    );
  }

  const riskData = Object.entries(stats?.risk_distribution || {}).map(([name, value]) => ({
    name,
    value,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">Security Operations Dashboard</h2>
          <p className="text-sm text-slate-400">
            Real-time overview of scanned URLs, ML classifications, and risk distribution.
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={loadStats}
            className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800/70 px-3.5 py-2 text-sm text-slate-200 hover:bg-slate-800"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
          <button
            onClick={() => onNavigate("scanner")}
            className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/20 hover:opacity-95"
          >
            Scan a URL
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wider">Total URLs Scanned</span>
            <Activity className="h-5 w-5 text-cyan-400" />
          </div>
          <p className="mt-3 text-3xl font-bold text-white">{stats?.total_scans ?? 0}</p>
        </div>

        <div className="rounded-2xl border border-red-500/25 bg-[#0d1526] p-5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wider">Potential Phishing</span>
            <ShieldAlert className="h-5 w-5 text-red-400" />
          </div>
          <p className="mt-3 text-3xl font-bold text-red-400">
            {stats?.phishing_detections ?? 0}
          </p>
        </div>

        <div className="rounded-2xl border border-emerald-500/25 bg-[#0d1526] p-5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wider">Legitimate</span>
            <ShieldCheck className="h-5 w-5 text-emerald-400" />
          </div>
          <p className="mt-3 text-3xl font-bold text-emerald-400">
            {stats?.legitimate_classifications ?? 0}
          </p>
        </div>

        <div className="rounded-2xl border border-amber-500/25 bg-[#0d1526] p-5">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wider">High Risk Alerts</span>
            <AlertTriangle className="h-5 w-5 text-amber-400" />
          </div>
          <p className="mt-3 text-3xl font-bold text-amber-400">
            {stats?.risk_distribution?.High ?? 0}
          </p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-cyan-400">
            Risk Level Distribution
          </h3>
          {stats?.total_scans > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={riskData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={90}
                    paddingAngle={4}
                  >
                    {riskData.map((entry) => (
                      <Cell key={entry.name} fill={RISK_COLORS[entry.name] || "#38bdf8"} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      borderColor: "#334155",
                      borderRadius: "8px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-64 items-center justify-center text-sm text-slate-500">
              No scans recorded yet. Scan a URL to see live risk distribution.
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-cyan-400">
            Daily Scan Activity
          </h3>
          {stats?.daily_activity?.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.daily_activity}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
                  <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      borderColor: "#334155",
                      borderRadius: "8px",
                    }}
                  />
                  <Bar dataKey="legitimate" name="Legitimate" fill="#22c55e" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="phishing" name="Potential Phishing" fill="#ef4444" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-64 items-center justify-center text-sm text-slate-500">
              No scan activity yet.
            </div>
          )}
        </div>
      </div>

      {/* Recent Activity */}
      <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-cyan-400">
            Recent Scan Activity
          </h3>
          <button
            onClick={() => onNavigate("history")}
            className="text-xs text-cyan-400 hover:underline"
          >
            View All History
          </button>
        </div>

        {stats?.recent_scans?.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <th className="py-2.5 pr-4">URL</th>
                  <th className="py-2.5 pr-4">Prediction</th>
                  <th className="py-2.5 pr-4">Risk</th>
                  <th className="py-2.5">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {stats.recent_scans.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-800/30">
                    <td className="max-w-xs truncate py-2.5 pr-4 font-mono text-xs text-slate-200">
                      {item.normalized_url}
                    </td>
                    <td className="py-2.5 pr-4">
                      <span
                        className={`font-medium ${
                          item.prediction === "Potential Phishing"
                            ? "text-red-400"
                            : "text-emerald-400"
                        }`}
                      >
                        {item.prediction}
                      </span>
                    </td>
                    <td className="py-2.5 pr-4 text-xs text-slate-300">{item.risk_level}</td>
                    <td className="py-2.5 text-xs text-slate-400">{item.detection_source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-slate-500">No scans recorded yet.</p>
        )}
      </div>
    </div>
  );
}
