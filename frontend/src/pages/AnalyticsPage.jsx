import React, { useEffect, useState } from "react";
import { Award, Cpu } from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { fetchModelMetrics } from "../services/api";

export default function AnalyticsPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchModelMetrics()
      .then(setReport)
      .catch((err) => setError(err.message || "Failed to load model metrics."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-slate-400">Loading ML model analytics...</div>;
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-500/40 bg-red-500/10 p-4 text-red-300">
        {error}
      </div>
    );
  }

  const comparisonData = (report?.models || []).map((m) => ({
    name: m.model_name,
    Accuracy: +(m.accuracy * 100).toFixed(1),
    Precision: +(m.precision * 100).toFixed(1),
    Recall: +(m.recall * 100).toFixed(1),
    "F1 Score": +(m.f1_score * 100).toFixed(1),
  }));

  const bestModelObj = (report?.models || []).find(
    (m) => m.model_name === report?.best_model
  );

  const importanceData = bestModelObj
    ? Object.entries(bestModelObj.feature_importances || {})
        .slice(0, 10)
        .map(([feature, score]) => ({
          feature,
          importance: +(score * 100).toFixed(2),
        }))
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">ML Analytics & Model Comparison</h2>
        <p className="text-sm text-slate-400">
          Real evaluation metrics on held-out test domains ({report?.split_strategy}).
        </p>
      </div>

      {/* Best Model Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-cyan-500/30 bg-cyan-500/10 p-5">
        <div className="flex items-center gap-3">
          <Award className="h-8 w-8 text-cyan-400" />
          <div>
            <p className="text-xs uppercase tracking-wider text-cyan-300">Selected Best Model</p>
            <h3 className="text-xl font-bold text-white">{report?.best_model}</h3>
          </div>
        </div>
        <div className="flex flex-wrap gap-6 text-sm">
          <div>
            <span className="block text-xs text-slate-400">Dataset Rows</span>
            <span className="font-semibold text-white">{report?.dataset_rows}</span>
          </div>
          <div>
            <span className="block text-xs text-slate-400">Train / Test Split</span>
            <span className="font-semibold text-white">
              {report?.train_rows} / {report?.test_rows}
            </span>
          </div>
        </div>
      </div>

      {/* Model Comparison Chart */}
      <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-cyan-400">
          Classifier Performance Comparison (%)
        </h3>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={comparisonData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} domain={[0, 100]} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0f172a",
                  borderColor: "#334155",
                  borderRadius: "8px",
                }}
              />
              <Legend />
              <Bar dataKey="Accuracy" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Precision" fill="#06b6d4" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Recall" fill="#22c55e" radius={[4, 4, 0, 0]} />
              <Bar dataKey="F1 Score" fill="#f59e0b" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Metrics Table & Confusion Matrix */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-cyan-400">
            Evaluation Metrics Table
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-slate-800 text-xs uppercase text-slate-400">
                  <th className="py-2 pr-3">Model</th>
                  <th className="py-2 pr-3">Acc</th>
                  <th className="py-2 pr-3">Prec</th>
                  <th className="py-2 pr-3">Rec</th>
                  <th className="py-2 pr-3">F1</th>
                  <th className="py-2">ROC-AUC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {(report?.models || []).map((m) => (
                  <tr key={m.model_name}>
                    <td className="py-2.5 pr-3 font-medium text-white">{m.model_name}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{(m.accuracy * 100).toFixed(1)}%</td>
                    <td className="py-2.5 pr-3 text-slate-300">{(m.precision * 100).toFixed(1)}%</td>
                    <td className="py-2.5 pr-3 text-slate-300">{(m.recall * 100).toFixed(1)}%</td>
                    <td className="py-2.5 pr-3 font-semibold text-cyan-300">
                      {(m.f1_score * 100).toFixed(1)}%
                    </td>
                    <td className="py-2.5 text-slate-300">
                      {m.roc_auc != null ? m.roc_auc.toFixed(3) : "N/A"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {bestModelObj?.confusion_matrix && (
          <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
            <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-cyan-400">
              Confusion Matrix ({bestModelObj.model_name})
            </h3>
            <div className="grid grid-cols-2 gap-3 text-center">
              <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4">
                <p className="text-xs text-slate-400">True Negative (Legitimate)</p>
                <p className="mt-1 text-2xl font-bold text-emerald-400">
                  {bestModelObj.confusion_matrix[0][0]}
                </p>
              </div>
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4">
                <p className="text-xs text-slate-400">False Positive</p>
                <p className="mt-1 text-2xl font-bold text-amber-400">
                  {bestModelObj.confusion_matrix[0][1]}
                </p>
              </div>
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4">
                <p className="text-xs text-slate-400">False Negative</p>
                <p className="mt-1 text-2xl font-bold text-amber-400">
                  {bestModelObj.confusion_matrix[1][0]}
                </p>
              </div>
              <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4">
                <p className="text-xs text-slate-400">True Positive (Phishing)</p>
                <p className="mt-1 text-2xl font-bold text-red-400">
                  {bestModelObj.confusion_matrix[1][1]}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Global Feature Importance */}
      {importanceData.length > 0 && (
        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-cyan-400">
            <Cpu className="h-4 w-4" />
            Top 10 Most Important URL Features (%)
          </h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={importanceData} layout="vertical" margin={{ left: 40 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" fontSize={12} />
                <YAxis type="category" dataKey="feature" stroke="#cbd5e1" fontSize={12} width={150} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                  }}
                />
                <Bar dataKey="importance" name="Importance (%)" fill="#06b6d4" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}
