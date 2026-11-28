import React from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ShieldAlert,
  ShieldCheck,
  Info,
  Cpu,
  Globe,
  Lock,
} from "lucide-react";

export function getRiskStyles(riskLevel, prediction) {
  if (prediction === "Potential Phishing" || riskLevel === "High") {
    return {
      border: "border-red-500/40",
      bg: "bg-red-500/10",
      text: "text-red-400",
      badge: "bg-red-500/20 text-red-300 border border-red-500/40",
      bar: "bg-red-500",
      Icon: ShieldAlert,
    };
  }
  if (riskLevel === "Medium") {
    return {
      border: "border-amber-500/40",
      bg: "bg-amber-500/10",
      text: "text-amber-400",
      badge: "bg-amber-500/20 text-amber-300 border border-amber-500/40",
      bar: "bg-amber-500",
      Icon: AlertTriangle,
    };
  }
  return {
    border: "border-emerald-500/40",
    bg: "bg-emerald-500/10",
    text: "text-emerald-400",
    badge: "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40",
    bar: "bg-emerald-500",
    Icon: ShieldCheck,
  };
}

export default function ScanResultCard({ result }) {
  if (!result) return null;

  const styles = getRiskStyles(result.risk_level, result.prediction);
  const StatusIcon = styles.Icon;
  const probPercent = Math.round((result.phishing_probability || 0) * 100);

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Primary Verdict Card */}
      <div className={`rounded-2xl border ${styles.border} ${styles.bg} p-6 shadow-xl`}>
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div className="flex items-start gap-4">
            <div className={`rounded-xl p-3 ${styles.badge}`}>
              <StatusIcon className="h-8 w-8" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className={`text-2xl font-bold ${styles.text}`}>
                  {result.prediction}
                </h3>
                <span className={`rounded-full px-3 py-0.5 text-xs font-semibold ${styles.badge}`}>
                  Risk: {result.risk_level}
                </span>
              </div>
              <p className="mt-1 break-all font-mono text-sm text-slate-300">
                {result.normalized_url}
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Detection Source: <span className="text-cyan-300">{result.detection_source}</span>
              </p>
            </div>
          </div>

          <div className="min-w-[200px] rounded-xl border border-slate-700/60 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Phishing Probability</span>
              <span className={`text-base font-bold ${styles.text}`}>{probPercent}%</span>
            </div>
            <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
              <div
                className={`h-full rounded-full transition-all duration-500 ${styles.bar}`}
                style={{ width: `${Math.max(probPercent, 3)}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Reasons & Recommendations */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h4 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-cyan-400">
            <Cpu className="h-4 w-4" />
            Why It Was Classified This Way
          </h4>
          <ul className="space-y-2.5 text-sm text-slate-300">
            {(result.reasons || []).map((reason, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-cyan-400" />
                <span>{reason}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h4 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-blue-400">
            <Lock className="h-4 w-4" />
            Security Recommendations
          </h4>
          <ul className="space-y-2.5 text-sm text-slate-300">
            {(result.recommendations || []).map((rec, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-blue-400" />
                <span>{rec}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Threat Intelligence Status */}
      {result.threat_intel && (
        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-cyan-400">
              <Globe className="h-4 w-4" />
              Threat Intelligence Feed Check
            </h4>
            <span
              className={`rounded-full px-3 py-0.5 text-xs font-medium ${
                result.threat_intel.matched
                  ? "bg-red-500/20 text-red-300 border border-red-500/40"
                  : "bg-slate-800 text-slate-300 border border-slate-700"
              }`}
            >
              {result.threat_intel.matched
                ? `Matched: ${result.threat_intel.matched_sources.join(", ")}`
                : "No Feed Match"}
            </span>
          </div>
          <p className="mt-2 text-sm text-slate-300">{result.threat_intel.note}</p>
          <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-400">
            {Object.entries(result.threat_intel.feed_status || {}).map(([feed, status]) => (
              <span
                key={feed}
                className="rounded-lg border border-slate-800 bg-slate-900/70 px-2.5 py-1"
              >
                {feed}: <span className="text-slate-200">{status}</span>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Explainable AI Feature Analysis Table */}
      {result.feature_analysis && result.feature_analysis.length > 0 && (
        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h4 className="mb-3 text-sm font-semibold uppercase tracking-wider text-cyan-400">
            Explainable AI — URL Feature Breakdown
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <th className="py-2.5 pr-4">Feature</th>
                  <th className="py-2.5 pr-4">Extracted Value</th>
                  <th className="py-2.5 pr-4">Model Importance</th>
                  <th className="py-2.5">Signal</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {result.feature_analysis.slice(0, 12).map((item) => (
                  <tr key={item.feature} className="hover:bg-slate-800/30">
                    <td className="py-2.5 pr-4">
                      <div className="font-mono text-xs text-slate-200">{item.feature}</div>
                      <div className="text-xs text-slate-400">{item.description}</div>
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-slate-200">{item.value}</td>
                    <td className="py-2.5 pr-4">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-20 overflow-hidden rounded-full bg-slate-800">
                          <div
                            className="h-full bg-cyan-400"
                            style={{ width: `${Math.min(item.importance * 400, 100)}%` }}
                          />
                        </div>
                        <span className="text-xs text-slate-400">
                          {(item.importance * 100).toFixed(1)}%
                        </span>
                      </div>
                    </td>
                    <td className="py-2.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          item.risk_signal === "Elevated Risk"
                            ? "bg-amber-500/20 text-amber-300 border border-amber-500/30"
                            : "bg-slate-800 text-slate-300"
                        }`}
                      >
                        {item.risk_signal}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Safety Disclaimer */}
      <div className="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs text-slate-400">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
        <p>{result.disclaimer}</p>
      </div>
    </div>
  );
}
