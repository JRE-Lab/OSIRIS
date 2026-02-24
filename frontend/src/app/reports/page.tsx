"use client";

import { useEffect, useState } from "react";
import { getReports, generateReport, generateFullReport, type Report, type FullIntelReportRequest } from "@/lib/api";
import { MODULE_LABELS, formatTimeAgo } from "@/lib/utils";

const EMPHASIS_OPTIONS = [
  "Cyber / Information Warfare",
  "Economic / Financial",
  "Military / Kinetic",
  "Political / Diplomatic",
  "Social / Civil Unrest",
  "Supply Chain / Trade",
  "Maritime / Naval",
  "CBRN / WMD",
  "Terrorism / Extremism",
  "Disinformation / Influence Ops",
];

const MODULE_OPTIONS = Object.entries(MODULE_LABELS);

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [generating, setGenerating] = useState(false);
  const [generatingFull, setGeneratingFull] = useState(false);
  const [selectedReport, setSelectedReport] = useState<Report | null>(null);
  const [showFullForm, setShowFullForm] = useState(false);

  // Full report form state
  const [fullForm, setFullForm] = useState<FullIntelReportRequest>({
    title: "",
    area_topic: "",
    time_window_hours: 72,
    forecast_horizon: "30 days",
    kiq_1: "",
    kiq_2: "",
    kiq_3: "",
    kiq_4: "",
    kiq_5: "",
    decision_dod: "",
    decision_tactical: "",
    decision_investor: "",
    decision_executive: "",
    constraints: "",
    geographic_scope: "",
    emphasis: [],
    include_modules: [],
  });

  useEffect(() => {
    getReports().then(setReports).catch(() => {});
  }, []);

  async function handleGenerate() {
    setGenerating(true);
    try {
      const report = await generateReport({ time_window_hours: 24, focus: "overall threat assessment" });
      setReports((prev) => [report, ...prev]);
      setSelectedReport(report);
    } catch {
      alert("Failed to generate report. Check Claude API key in settings.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleGenerateFull() {
    setGeneratingFull(true);
    try {
      const report = await generateFullReport(fullForm);
      setReports((prev) => [report, ...prev]);
      setSelectedReport(report);
      setShowFullForm(false);
    } catch {
      alert("Failed to generate full report. Check Claude API key and ensure signals exist.");
    } finally {
      setGeneratingFull(false);
    }
  }

  function updateFullForm(field: string, value: unknown) {
    setFullForm((prev) => ({ ...prev, [field]: value }));
  }

  function toggleEmphasis(item: string) {
    setFullForm((prev) => ({
      ...prev,
      emphasis: prev.emphasis?.includes(item)
        ? prev.emphasis.filter((e) => e !== item)
        : [...(prev.emphasis || []), item],
    }));
  }

  function toggleModule(mod: string) {
    setFullForm((prev) => ({
      ...prev,
      include_modules: prev.include_modules?.includes(mod)
        ? prev.include_modules.filter((m) => m !== mod)
        : [...(prev.include_modules || []), mod],
    }));
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Intelligence Reports</h1>
          <p className="text-sm text-gray-400 mt-1">AI-generated briefs and comprehensive intelligence products</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowFullForm(!showFullForm)}
            className="bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
          >
            {showFullForm ? "Close Report Builder" : "Full Intelligence Report"}
          </button>
          <button
            onClick={handleGenerate}
            disabled={generating}
            className="bg-amber-500 hover:bg-amber-600 disabled:opacity-50 text-black px-4 py-2 rounded-lg text-sm font-medium transition-colors"
          >
            {generating ? "Generating..." : "Generate AI Brief"}
          </button>
        </div>
      </div>

      {/* Full Intelligence Report Builder Form */}
      {showFullForm && (
        <div className="bg-gray-900 border border-purple-500/30 rounded-xl p-6 space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-purple-400">Intelligence Report Builder</h2>
              <p className="text-xs text-gray-500 mt-1">Configure parameters for a comprehensive multi-audience intelligence assessment</p>
            </div>
            <span className="text-xs text-gray-600 bg-gray-800 px-2 py-1 rounded">Requires Claude API Key</span>
          </div>

          {/* Row 1: Title + Area/Topic */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Report Title</label>
              <input
                type="text"
                value={fullForm.title}
                onChange={(e) => updateFullForm("title", e.target.value)}
                placeholder="e.g. Eastern Mediterranean Threat Assessment"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Area / Topic</label>
              <input
                type="text"
                value={fullForm.area_topic}
                onChange={(e) => updateFullForm("area_topic", e.target.value)}
                placeholder="e.g. Maritime security in contested waters"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none"
              />
            </div>
          </div>

          {/* Row 2: Time Window + Forecast + Geo */}
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-gray-400 mb-1">Time Window (hours)</label>
              <input
                type="number"
                value={fullForm.time_window_hours}
                onChange={(e) => updateFullForm("time_window_hours", parseInt(e.target.value) || 72)}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 focus:border-purple-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Forecast Horizon</label>
              <input
                type="text"
                value={fullForm.forecast_horizon}
                onChange={(e) => updateFullForm("forecast_horizon", e.target.value)}
                placeholder="30 days"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-400 mb-1">Geographic Scope</label>
              <input
                type="text"
                value={fullForm.geographic_scope}
                onChange={(e) => updateFullForm("geographic_scope", e.target.value)}
                placeholder="e.g. Eastern Mediterranean, Global"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none"
              />
            </div>
          </div>

          {/* KIQs */}
          <div>
            <label className="block text-xs text-gray-400 mb-2">Key Intelligence Questions (KIQs)</label>
            <div className="space-y-2">
              {[1, 2, 3, 4, 5].map((n) => (
                <input
                  key={n}
                  type="text"
                  value={(fullForm as Record<string, unknown>)[`kiq_${n}`] as string || ""}
                  onChange={(e) => updateFullForm(`kiq_${n}`, e.target.value)}
                  placeholder={`KIQ ${n}: e.g. What is the likelihood of escalation in the next 30 days?`}
                  className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none"
                />
              ))}
            </div>
          </div>

          {/* Decisions to Support */}
          <div>
            <label className="block text-xs text-gray-400 mb-2">Decisions to Support (by audience)</label>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <span className="text-[10px] text-gray-500 uppercase">DoD / National Security</span>
                <input
                  type="text"
                  value={fullForm.decision_dod}
                  onChange={(e) => updateFullForm("decision_dod", e.target.value)}
                  placeholder="e.g. Force posture adjustments"
                  className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none mt-1"
                />
              </div>
              <div>
                <span className="text-[10px] text-gray-500 uppercase">Tactical / Field Operators</span>
                <input
                  type="text"
                  value={fullForm.decision_tactical}
                  onChange={(e) => updateFullForm("decision_tactical", e.target.value)}
                  placeholder="e.g. Operational threat awareness"
                  className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none mt-1"
                />
              </div>
              <div>
                <span className="text-[10px] text-gray-500 uppercase">Investor / Financial</span>
                <input
                  type="text"
                  value={fullForm.decision_investor}
                  onChange={(e) => updateFullForm("decision_investor", e.target.value)}
                  placeholder="e.g. Portfolio risk exposure"
                  className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none mt-1"
                />
              </div>
              <div>
                <span className="text-[10px] text-gray-500 uppercase">Executive / Policy</span>
                <input
                  type="text"
                  value={fullForm.decision_executive}
                  onChange={(e) => updateFullForm("decision_executive", e.target.value)}
                  placeholder="e.g. Strategic resource allocation"
                  className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none mt-1"
                />
              </div>
            </div>
          </div>

          {/* Constraints */}
          <div>
            <label className="block text-xs text-gray-400 mb-1">Constraints / Special Instructions</label>
            <textarea
              value={fullForm.constraints}
              onChange={(e) => updateFullForm("constraints", e.target.value)}
              placeholder="e.g. Focus on OSINT sources only. Exclude classified references."
              rows={2}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-gray-200 placeholder-gray-600 focus:border-purple-500 focus:outline-none resize-none"
            />
          </div>

          {/* Emphasis Checkboxes */}
          <div>
            <label className="block text-xs text-gray-400 mb-2">Required Emphasis</label>
            <div className="flex flex-wrap gap-2">
              {EMPHASIS_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  onClick={() => toggleEmphasis(opt)}
                  className={`px-3 py-1 rounded-full text-xs transition-colors ${
                    fullForm.emphasis?.includes(opt)
                      ? "bg-purple-500/20 text-purple-300 border border-purple-500/40"
                      : "bg-gray-800 text-gray-500 border border-gray-700 hover:border-gray-600"
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          {/* Module Selection */}
          <div>
            <label className="block text-xs text-gray-400 mb-2">Include Modules (empty = all)</label>
            <div className="flex flex-wrap gap-2">
              {MODULE_OPTIONS.map(([key, label]) => (
                <button
                  key={key}
                  onClick={() => toggleModule(key)}
                  className={`px-3 py-1 rounded-full text-xs transition-colors ${
                    fullForm.include_modules?.includes(key)
                      ? "bg-blue-500/20 text-blue-300 border border-blue-500/40"
                      : "bg-gray-800 text-gray-500 border border-gray-700 hover:border-gray-600"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {/* Generate Button */}
          <div className="flex items-center justify-between pt-2 border-t border-gray-800">
            <p className="text-xs text-gray-600">
              Generates a 3,000-5,000 word multi-audience intelligence report via Claude AI
            </p>
            <button
              onClick={handleGenerateFull}
              disabled={generatingFull}
              className="bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white px-6 py-2.5 rounded-lg text-sm font-medium transition-colors"
            >
              {generatingFull ? "Generating Report..." : "Generate Full Intelligence Report"}
            </button>
          </div>
        </div>
      )}

      {/* Report List + Viewer */}
      <div className="grid grid-cols-3 gap-4">
        {/* Report List */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-4 max-h-[600px] overflow-y-auto">
          <h2 className="text-xs text-gray-500 uppercase tracking-wider mb-3">Reports</h2>
          {reports.length === 0 ? (
            <p className="text-sm text-gray-500">No reports yet. Generate an AI brief or build a full report.</p>
          ) : (
            <div className="space-y-2">
              {reports.map((r) => (
                <button
                  key={r.id}
                  onClick={() => setSelectedReport(r)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
                    selectedReport?.id === r.id ? "bg-amber-500/10 border border-amber-500/30" : "bg-gray-800/50 hover:bg-gray-800"
                  }`}
                >
                  <p className="text-gray-200 truncate">{r.title}</p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {MODULE_LABELS[r.module] || r.module} &middot; {formatTimeAgo(r.created_at)}
                    {r.ai_generated && <span className="ml-1 text-amber-400">AI</span>}
                  </p>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Report Viewer */}
        <div className="col-span-2 bg-gray-900 border border-gray-800 rounded-xl p-6 max-h-[600px] overflow-y-auto">
          {selectedReport ? (
            <div>
              <h2 className="text-lg font-bold text-gray-200">{selectedReport.title}</h2>
              <p className="text-xs text-gray-500 mt-1">
                {formatTimeAgo(selectedReport.created_at)} &middot;{" "}
                {selectedReport.ai_generated ? "AI Generated" : "Manual"}
              </p>
              <hr className="border-gray-800 my-4" />
              <div className="prose prose-invert prose-sm max-w-none whitespace-pre-wrap text-gray-300">
                {selectedReport.content_md}
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-center h-full text-gray-500">
              <p>Select a report to view, or generate a new intelligence product</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
