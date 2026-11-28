import React, { useEffect, useState } from "react";
import { History, Search, Eye, X, RefreshCw } from "lucide-react";
import { fetchHistory, fetchScanDetail } from "../services/api";
import ScanResultCard from "../components/ScanResultCard";

export default function HistoryPage() {
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedDetail, setSelectedDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const loadHistory = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchHistory(100);
      setItems(data);
    } catch (err) {
      setError(err.message || "Failed to load scan history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleViewDetail = async (id) => {
    setDetailLoading(true);
    try {
      const detail = await fetchScanDetail(id);
      setSelectedDetail(detail);
    } catch (err) {
      setError(err.message || "Failed to load scan details.");
    } finally {
      setDetailLoading(false);
    }
  };

  const filtered = items.filter((item) =>
    item.normalized_url.toLowerCase().includes(search.toLowerCase()) ||
    item.prediction.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white">Detection History</h2>
          <p className="text-sm text-slate-400">
            Review previously scanned URLs stored in the SQLite database.
          </p>
        </div>
        <button
          onClick={loadHistory}
          className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800/70 px-3.5 py-2 text-sm text-slate-200 hover:bg-slate-800"
        >
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      {/* Search Bar */}
      <div className="relative">
        <Search className="absolute left-3.5 top-3.5 h-4 w-4 text-slate-400" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Filter by URL or classification..."
          className="w-full rounded-xl border border-slate-800 bg-[#0d1526] py-3 pl-10 pr-4 text-sm text-white placeholder-slate-500 focus:border-cyan-400 focus:outline-none"
        />
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      {selectedDetail && (
        <div className="rounded-2xl border border-cyan-500/40 bg-[#09101f] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-cyan-400">
              <History className="h-4 w-4" />
              Saved Scan Report #{selectedDetail.id}
            </h3>
            <button
              onClick={() => setSelectedDetail(null)}
              className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
          <ScanResultCard result={selectedDetail} />
        </div>
      )}

      <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
        {loading ? (
          <p className="text-sm text-slate-400">Loading history...</p>
        ) : filtered.length === 0 ? (
          <p className="text-sm text-slate-500">No matching scan records found.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <th className="py-2.5 pr-4">URL</th>
                  <th className="py-2.5 pr-4">Prediction</th>
                  <th className="py-2.5 pr-4">Probability</th>
                  <th className="py-2.5 pr-4">Risk</th>
                  <th className="py-2.5 pr-4">Source</th>
                  <th className="py-2.5 pr-4">Timestamp</th>
                  <th className="py-2.5">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filtered.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-800/30">
                    <td className="max-w-xs truncate py-3 pr-4 font-mono text-xs text-slate-200">
                      {item.normalized_url}
                    </td>
                    <td className="py-3 pr-4">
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
                    <td className="py-3 pr-4 text-xs text-slate-300">
                      {Math.round(item.phishing_probability * 100)}%
                    </td>
                    <td className="py-3 pr-4">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs ${
                          item.risk_level === "High"
                            ? "bg-red-500/20 text-red-300"
                            : item.risk_level === "Medium"
                              ? "bg-amber-500/20 text-amber-300"
                              : "bg-emerald-500/20 text-emerald-300"
                        }`}
                      >
                        {item.risk_level}
                      </span>
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-400">{item.detection_source}</td>
                    <td className="py-3 pr-4 text-xs text-slate-400">
                      {new Date(item.scan_timestamp).toLocaleString()}
                    </td>
                    <td className="py-3">
                      <button
                        onClick={() => handleViewDetail(item.id)}
                        disabled={detailLoading}
                        className="flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-xs text-cyan-300 hover:bg-slate-800"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
