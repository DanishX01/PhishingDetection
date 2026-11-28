import React, { useState } from "react";
import { QrCode, Upload, Loader2, ShieldAlert } from "lucide-react";
import { scanQrCode } from "../services/api";
import ScanResultCard from "../components/ScanResultCard";

export default function QrScannerPage() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (!selected) return;
    setFile(selected);
    setPreview(URL.createObjectURL(selected));
    setError("");
    setResult(null);
  };

  const handleScanQr = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a QR code image first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await scanQrCode(file);
      setResult(data);
    } catch (err) {
      setError(err.message || "Failed to decode or analyze the QR code.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">QR Code Phishing Scanner</h2>
        <p className="text-sm text-slate-400">
          Safely extract and analyze URLs hidden inside QR codes without opening them in a browser.
        </p>
      </div>

      <form
        onSubmit={handleScanQr}
        className="rounded-2xl border border-slate-800 bg-[#0d1526] p-6 shadow-xl"
      >
        <div className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-700 bg-slate-900/50 p-8 text-center">
          {preview ? (
            <img
              src={preview}
              alt="Uploaded QR Preview"
              className="mb-4 max-h-48 rounded-lg border border-slate-700 bg-white p-2"
            />
          ) : (
            <QrCode className="mb-3 h-12 w-12 text-cyan-400" />
          )}

          <label className="cursor-pointer rounded-xl border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-sm font-medium text-cyan-300 hover:bg-cyan-500/20">
            <span className="flex items-center gap-2">
              <Upload className="h-4 w-4" />
              {file ? "Change QR Image" : "Upload QR Code Image (PNG, JPG, WEBP)"}
            </span>
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              onChange={handleFileChange}
              className="hidden"
            />
          </label>
          {file && <p className="mt-2 text-xs text-slate-400">{file.name}</p>}
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <p className="flex items-center gap-2 text-xs text-slate-400">
            <ShieldAlert className="h-4 w-4 text-amber-400" />
            Extracted URLs are never visited or executed automatically.
          </p>
          <button
            type="submit"
            disabled={loading || !file}
            className="flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-6 py-3 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/20 hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Decoding & Analyzing...
              </>
            ) : (
              <>
                <QrCode className="h-4 w-4" />
                Extract & Analyze QR
              </>
            )}
          </button>
        </div>

        {error && (
          <div className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}
      </form>

      <ScanResultCard result={result} />
    </div>
  );
}
