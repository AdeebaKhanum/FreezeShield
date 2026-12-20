import React, { useEffect, useState } from "react";
import {
  AlertOctagon,
  CheckCircle2,
  FileText,
  FolderKanban,
  Send,
  Users,
} from "lucide-react";
import { api } from "../lib/api";
import { Card, LoadingState, StatusBadge, formatDateTime, formatINR } from "../components/ui";

export function AdminDashboardPage({ refreshKey }: { refreshKey: number }) {
  const [overview, setOverview] = useState<any>(null);
  const [cases, setCases] = useState<any[]>([]);
  const [selectedCase, setSelectedCase] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const [reviewStatus, setReviewStatus] = useState("In Review");
  const [noteType, setNoteType] = useState("note");
  const [noteContent, setNoteContent] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const load = () => {
    setLoading(true);
    Promise.all([api.adminOverview(), api.adminCases()])
      .then(([ov, cs]) => {
        setOverview(ov);
        setCases(cs);
        if (cs.length > 0) {
          return api.adminCaseDetail(cs[0].id).then((d) => {
            setSelectedCase(d);
            setReviewStatus(d.internal_review_status);
          });
        }
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [refreshKey]);

  const inspectCase = async (id: number) => {
    const d = await api.adminCaseDetail(id);
    setSelectedCase(d);
    setReviewStatus(d.internal_review_status);
  };

  const handleReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCase) return;
    setSubmitting(true);
    try {
      const updated = await api.adminReviewCase(selectedCase.id, {
        internal_review_status: reviewStatus,
        note_type: noteType,
        note_content: noteContent,
      });
      setSelectedCase(updated);
      setNoteContent("");
      const updatedList = await api.adminCases();
      setCases(updatedList);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading || !overview) return <LoadingState label="Loading Admin Operations Console..." />;

  const { stats } = overview;
  const kpis = [
    { label: "Total Merchants", value: stats.total_merchants, icon: Users },
    { label: "Active Cases", value: stats.total_active_cases, icon: FolderKanban },
    { label: "Awaiting Ops Review", value: stats.cases_awaiting_review, icon: AlertOctagon },
    { label: "High-Risk Alerts", value: stats.high_risk_alerts, icon: AlertOctagon },
    { label: "Documents Uploaded", value: stats.documents_uploaded, icon: FileText },
    { label: "Case Prep Completion", value: `${stats.completion_rate}%`, icon: CheckCircle2 },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-lg font-semibold text-slate-900">Admin &amp; Operations Console</h2>
        <p className="text-xs text-slate-500">
          Internal operations view for reviewing merchant freeze cases, inspecting OCR documents, and flagging missing evidence.
        </p>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        {kpis.map((k) => (
          <Card key={k.label} className="p-4">
            <p className="text-[11px] font-medium text-slate-500">{k.label}</p>
            <p className="mt-1.5 text-xl font-bold text-slate-900 tabular-nums">{k.value}</p>
          </Card>
        ))}
      </div>

      {/* Case Management Table */}
      <Card className="overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5">
          <h3 className="text-sm font-semibold text-slate-900">Case Management Queue</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 uppercase tracking-wider border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5 font-medium">Case Ref</th>
                <th className="px-4 py-2.5 font-medium">Merchant</th>
                <th className="px-4 py-2.5 font-medium text-right">Hold Amount</th>
                <th className="px-4 py-2.5 font-medium">Merchant Status</th>
                <th className="px-4 py-2.5 font-medium">Internal Ops Status</th>
                <th className="px-4 py-2.5 font-medium">Docs / Matches</th>
                <th className="px-4 py-2.5 font-medium">Updated</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cases.map((c) => (
                <tr
                  key={c.id}
                  onClick={() => inspectCase(c.id)}
                  className={`cursor-pointer ${
                    selectedCase?.id === c.id ? "bg-slate-50" : "hover:bg-slate-50/70"
                  }`}
                >
                  <td className="px-4 py-3 font-mono font-semibold text-[#0F294A]">{c.case_ref}</td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-900">{c.merchant_name}</div>
                    <div className="text-[11px] text-slate-400">{c.owner_name}</div>
                  </td>
                  <td className="px-4 py-3 text-right font-semibold tabular-nums">{formatINR(c.freeze_amount)}</td>
                  <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                  <td className="px-4 py-3"><StatusBadge status={c.internal_review_status} /></td>
                  <td className="px-4 py-3 text-slate-600">{c.documents_count} docs / {c.matches_count} matches</td>
                  <td className="px-4 py-3 text-slate-500">{formatDateTime(c.updated_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Case Inspector */}
      {selectedCase && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          <Card className="p-5 lg:col-span-2 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">
                  Inspecting {selectedCase.case_ref} — {selectedCase.merchant.business_name}
                </h3>
                <p className="text-xs text-slate-500">{selectedCase.title}</p>
              </div>
              <StatusBadge status={selectedCase.internal_review_status} />
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                Uploaded Documents ({selectedCase.documents.length})
              </h4>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {selectedCase.documents.map((d: any) => (
                  <div key={d.id} className="rounded-lg border border-slate-200 p-3 text-xs">
                    <p className="font-semibold text-slate-900">{d.original_filename}</p>
                    <p className="text-[11px] text-slate-500">
                      {d.doc_type} • OCR: {d.ocr_engine}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                Evidence Matching Results ({selectedCase.evidence_matches.length})
              </h4>
              <div className="space-y-2">
                {selectedCase.evidence_matches.map((m: any) => (
                  <div key={m.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <div className="flex items-center justify-between font-semibold">
                      <span>{m.document_name}</span>
                      <StatusBadge status={m.match_status} />
                    </div>
                    <p className="mt-1 text-slate-600">{m.explanation}</p>
                  </div>
                ))}
              </div>
            </div>
          </Card>

          <Card className="p-5 space-y-4">
            <h3 className="text-sm font-semibold text-slate-900">Ops Review &amp; Internal Notes</h3>
            <form onSubmit={handleReviewSubmit} className="space-y-3 text-xs">
              <div>
                <label className="font-medium text-slate-700">Internal Review Status</label>
                <select
                  value={reviewStatus}
                  onChange={(e) => setReviewStatus(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
                >
                  <option value="Pending Triage">Pending Triage</option>
                  <option value="In Review">In Review</option>
                  <option value="Missing Evidence Flagged">Missing Evidence Flagged</option>
                  <option value="Prepared & Verified">Prepared &amp; Verified</option>
                </select>
              </div>
              <div>
                <label className="font-medium text-slate-700">Action Type</label>
                <select
                  value={noteType}
                  onChange={(e) => setNoteType(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2"
                >
                  <option value="note">Internal Note</option>
                  <option value="missing_evidence">Flag Missing Evidence</option>
                </select>
              </div>
              <div>
                <label className="font-medium text-slate-700">Note / Missing Evidence Detail</label>
                <textarea
                  rows={3}
                  value={noteContent}
                  onChange={(e) => setNoteContent(e.target.value)}
                  placeholder="Add ops review note or missing document item..."
                  className="mt-1 w-full rounded-lg border border-slate-300 p-2.5"
                />
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#0F294A] px-4 py-2 text-xs font-medium text-white hover:bg-[#173a66] cursor-pointer"
              >
                <Send className="h-3.5 w-3.5" />
                {submitting ? "Saving..." : "Save Ops Review"}
              </button>
            </form>

            <div className="border-t border-slate-200 pt-3 space-y-2">
              <h4 className="text-xs font-semibold text-slate-700">Previous Ops Notes</h4>
              {selectedCase.admin_notes.map((n: any) => (
                <div key={n.id} className="rounded-lg bg-slate-50 p-2.5 text-xs border border-slate-200">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-800">{n.admin_name}</span>
                    <span className="text-[10px] uppercase text-amber-700 font-medium">{n.note_type}</span>
                  </div>
                  <p className="mt-1 text-slate-600">{n.content}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
