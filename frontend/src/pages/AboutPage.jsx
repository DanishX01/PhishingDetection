import React from "react";
import { Shield, Cpu, Globe, Database, QrCode, AlertCircle } from "lucide-react";

export default function AboutPage() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white">About This Project</h2>
        <p className="text-sm text-slate-400">
          AI-Based Phishing Website Detection Using Machine Learning and Threat Intelligence
        </p>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-6">
        <div className="flex items-start gap-4">
          <div className="rounded-xl bg-cyan-500/15 p-3 text-cyan-400">
            <Shield className="h-7 w-7" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-white">Project Overview</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-300">
              Phishing attacks trick users into revealing passwords, banking credentials, or OTPs
              through deceptive URLs. This application combines lexical URL feature extraction,
              supervised Machine Learning classifiers (Random Forest, Decision Tree, and Logistic
              Regression), and live public Threat Intelligence feeds (OpenPhish and PhishTank) to
              assess URL risk without ever visiting or executing the suspicious link.
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h4 className="mb-2 flex items-center gap-2 font-semibold text-cyan-400">
            <Cpu className="h-4 w-4" />
            Machine Learning & Explainable AI
          </h4>
          <p className="text-sm text-slate-300">
            Extracts 18 purely URL-based features (length, HTTPS, IP host, subdomains, special
            characters, suspicious keywords, shorteners, punycode/unusual patterns). Trains and
            compares models using domain-grouped splitting (<code>GroupShuffleSplit</code>) to
            prevent domain leakage.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h4 className="mb-2 flex items-center gap-2 font-semibold text-cyan-400">
            <Globe className="h-4 w-4" />
            Threat Intelligence Integration
          </h4>
          <p className="text-sm text-slate-300">
            Normalizes URLs and checks them against cached OpenPhish and PhishTank feeds. Known
            feed matches are clearly separated from ML predictions, and missing feed matches are
            never treated as proof of safety.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h4 className="mb-2 flex items-center gap-2 font-semibold text-cyan-400">
            <QrCode className="h-4 w-4" />
            Safe QR Code Inspection
          </h4>
          <p className="text-sm text-slate-300">
            Uses OpenCV and Pillow on the backend to decode URLs embedded in QR code images and
            analyze them before a user ever opens them on a phone or browser.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0d1526] p-5">
          <h4 className="mb-2 flex items-center gap-2 font-semibold text-cyan-400">
            <Database className="h-4 w-4" />
            Persistent Scan History
          </h4>
          <p className="text-sm text-slate-300">
            All scans, probability scores, risk levels, and feature breakdowns are stored locally in
            SQLite via SQLAlchemy ORM with strict Pydantic input validation.
          </p>
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-2xl border border-amber-500/30 bg-amber-500/10 p-5 text-sm text-amber-200">
        <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-400" />
        <p>
          <strong>Important Security Notice:</strong> No automated ML or threat-feed tool can
          guarantee that a website is 100% safe. Always verify the domain name, check for HTTPS,
          and stay cautious with unexpected login or payment links.
        </p>
      </div>
    </div>
  );
}
