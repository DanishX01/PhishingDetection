import React, { useState } from "react";
import { SearchCheck, Loader2, Sparkles } from "lucide-react";
import { scanUrl } from "../services/api";
import ScanResultCard from "../components/ScanResultCard";

const SAMPLE_URLS = [
  { label: "Legitimate (GitHub)", url: "https://github.com/fastapi/fastapi" },
  {
    label: "Suspicious Pattern",
    url: "http://paypa1-secure-login-verify.example-phish1.com/webscr?cmd=login",
  },
  { label: "Raw IP URL", url: "http://192.168.10.45/admin/login.php?user=verify" },
  { label: "URL Shortener", url: "http://bit.ly/3xPhishVerifyAccount" },
];

export default function ScannerPage() {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleScan = async (e) => {
    e.preventDefault();
    if (!url.trim()) {
      setError("Please enter a website URL to scan.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await scanUrl(url.trim());
      setResult(data);
    } catch (err) {
      setError(err.message || "An error occurred while scanning the URL.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">URL Phishing Scanner</h2>
        <p className="text-sm text-slate-400">
          Analyze any website URL using lexical feature extraction, Machine Learning, and public
          threat intelligence feeds without visiting the target page.
        </p>
      </div>

      {/* Scanner Input Box */}
      <form
        onSubmit={handleScan}
        className="rounded-2xl border border-slate-800 bg-[#0d1526] p-6 shadow-xl"
      >
        <label htmlFor="url-input" className="mb-2 block text-xs font-semibold uppercase tracking-wider text-cyan-400">
          Enter Website URL
        </label>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            id="url-input"
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com/login"
            className="flex-1 rounded-xl border border-slate-700 bg-slate-900/90 px-4 py-3.5 font-mono text-sm text-white placeholder-slate-500 focus:border-cyan-400 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
          />
          <button
            type="submit"
            disabled={loading}
            className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-6 py-3.5 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/20 transition hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Analyzing...
              </>
            ) : (
              <>
                <SearchCheck className="h-4 w-4" />
                Scan Website
              </>
            )}
          </button>
        </div>

        {/* Quick Examples */}
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className="flex items-center gap-1 text-xs text-slate-400">
            <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
            Try examples:
          </span>
          {SAMPLE_URLS.map((sample) => (
            <button
              key={sample.label}
              type="button"
              onClick={() => setUrl(sample.url)}
              className="rounded-lg border border-slate-700/80 bg-slate-900/60 px-2.5 py-1 text-xs text-slate-300 hover:border-cyan-500/50 hover:text-cyan-300"
            >
              {sample.label}
            </button>
          ))}
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}
      </form>

      {loading && (
        <div className="rounded-2xl border border-cyan-500/30 bg-cyan-500/5 p-8 text-center">
          <Loader2 className="mx-auto h-8 w-8 animate-spin text-cyan-400" />
          <p className="mt-3 text-sm font-medium text-cyan-300">
            Extracting URL features, checking threat feeds, and running ML model...
          </p>
        </div>
      )}

      <ScanResultCard result={result} />
    </div>
  );
}
