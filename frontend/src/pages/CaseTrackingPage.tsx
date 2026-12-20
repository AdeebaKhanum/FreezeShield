import React, { useEffect, useState } from "react";
import { Clock, Info, Download, Plus } from "lucide-react";
import { api } from "../lib/api";
import { CaseSummaryItem, LanguageCode } from "../types";
import { Card, LoadingState, StatusBadge, formatDateTime, formatINR } from "../components/ui";

const TRACKING_COPY: Record<
  LanguageCode,
  {
    loading: string;
    title: string;
    subtitle: string;
    newCaseBtn: string;
    createTitle: string;
    caseTitleLabel: string;
    holdAmountLabel: string;
    bankNameLabel: string;
    noticeRefLabel: string;
    authorityLabel: string;
    expLabel: string;
    cancel: string;
    creating: string;
    createSubmit: string;
    honestTitle: string;
    honestBody: string;
    colCaseId: string;
    colTxn: string;
    colAmount: string;
    colStatus: string;
    colDocs: string;
    colPending: string;
    colUpdated: string;
    none: string;
    updateStatus: string;
    timelineTitle: string;
  }
> = {
  en: {
    loading: "Loading case tracking...",
    title: "Case Tracking & Grievance Timeline",
    subtitle: "Track document readiness and status changes. External bank/authority submissions are simulated for this demo.",
    newCaseBtn: "New Freeze Case",
    createTitle: "Create New Freeze Case",
    caseTitleLabel: "Case Title *",
    holdAmountLabel: "Hold / Freeze Amount (₹)",
    bankNameLabel: "Bank Name",
    noticeRefLabel: "Notice Reference",
    authorityLabel: "Investigating Authority",
    expLabel: "Merchant Explanation",
    cancel: "Cancel",
    creating: "Creating...",
    createSubmit: "Create Case",
    honestTitle: "Honest Integration Notice:",
    honestBody: "Freeze Shield does not imply that a bank or investigating authority has acknowledged or resolved a case unless confirmed externally. Statuses like “Submitted by Merchant” and “Resolved” are labelled as demo activity.",
    colCaseId: "Case ID",
    colTxn: "Related TXN",
    colAmount: "Hold Amount",
    colStatus: "Status",
    colDocs: "Docs",
    colPending: "Pending Actions",
    colUpdated: "Last Updated",
    none: "None",
    updateStatus: "Update Case Status",
    timelineTitle: "Case Change Timeline",
  },
  hi: {
    loading: "केस ट्रैकिंग लोड हो रही है...",
    title: "केस ट्रैकिंग और शिकायत टाइमलाइन",
    subtitle: "दस्तावेज़ तैयारी और स्थिति बदलाव ट्रैक करें। बाहरी बैंक/प्राधिकरण सबमिशन इस डेमो के लिए सिम्युलेटेड हैं।",
    newCaseBtn: "नया फ़्रीज़ केस",
    createTitle: "नया फ़्रीज़ केस बनाएँ",
    caseTitleLabel: "केस शीर्षक *",
    holdAmountLabel: "रोकी गई / फ़्रीज़ राशि (₹)",
    bankNameLabel: "बैंक का नाम",
    noticeRefLabel: "नोटिस संदर्भ",
    authorityLabel: "जाँच एजेंसी / प्राधिकरण",
    expLabel: "व्यापारी का स्पष्टीकरण",
    cancel: "रद्द करें",
    creating: "बन रहा है...",
    createSubmit: "केस बनाएँ",
    honestTitle: "ईमानदार एकीकरण सूचना:",
    honestBody: "Freeze Shield यह दावा नहीं करता कि किसी बैंक या जाँच एजेंसी ने केस स्वीकार या हल कर दिया है। “Submitted by Merchant” और “Resolved” जैसी स्थितियाँ डेमो गतिविधि हैं।",
    colCaseId: "केस ID",
    colTxn: "संबंधित TXN",
    colAmount: "रोकी गई राशि",
    colStatus: "स्थिति",
    colDocs: "दस्तावेज़",
    colPending: "लंबित कार्य",
    colUpdated: "अंतिम अपडेट",
    none: "कोई नहीं",
    updateStatus: "केस स्थिति अपडेट करें",
    timelineTitle: "केस बदलाव टाइमलाइन",
  },
  kn: {
    loading: "ಪ್ರಕರಣ ಟ್ರ್ಯಾಕಿಂಗ್ ಲೋಡ್ ಆಗುತ್ತಿದೆ...",
    title: "ಪ್ರಕರಣ ಟ್ರ್ಯಾಕಿಂಗ್ ಮತ್ತು ದೂರು ಟೈಮ್‌ಲೈನ್",
    subtitle: "ದಾಖಲೆ ಸಿದ್ಧತೆ ಮತ್ತು ಸ್ಥಿತಿ ಬದಲಾವಣೆಗಳನ್ನು ಟ್ರ್ಯಾಕ್ ಮಾಡಿ. ಬಾಹ್ಯ ಬ್ಯಾಂಕ್/ಪ್ರಾಧಿಕಾರ ಸಲ್ಲಿಕೆಗಳು ಈ ಡೆಮೊದಲ್ಲಿ ಸಿಮ್ಯುಲೇಟೆಡ್ ಆಗಿವೆ.",
    newCaseBtn: "ಹೊಸ ಫ್ರೀಜ್ ಪ್ರಕರಣ",
    createTitle: "ಹೊಸ ಫ್ರೀಜ್ ಪ್ರಕರಣ ರಚಿಸಿ",
    caseTitleLabel: "ಪ್ರಕರಣದ ಶೀರ್ಷಿಕೆ *",
    holdAmountLabel: "ತಡೆಹಿಡಿದ / ಫ್ರೀಜ್ ಮೊತ್ತ (₹)",
    bankNameLabel: "ಬ್ಯಾಂಕ್ ಹೆಸರು",
    noticeRefLabel: "ನೋಟಿಸ್ ಉಲ್ಲೇಖ",
    authorityLabel: "ತನಿಖಾ ಪ್ರಾಧಿಕಾರ",
    expLabel: "ವ್ಯಾಪಾರಿಯ ವಿವರಣೆ",
    cancel: "ರದ್ದುಮಾಡಿ",
    creating: "ರಚಿಸಲಾಗುತ್ತಿದೆ...",
    createSubmit: "ಪ್ರಕರಣ ರಚಿಸಿ",
    honestTitle: "ಪ್ರಾಮಾಣಿಕ ಏಕೀಕರಣ ಸೂಚನೆ:",
    honestBody: "ಬಾಹ್ಯವಾಗಿ ದೃಢೀಕರಿಸದ ಹೊರತು ಬ್ಯಾಂಕ್ ಅಥವಾ ತನಿಖಾ ಪ್ರಾಧಿಕಾರವು ಪ್ರಕರಣವನ್ನು ಪರಿಹರಿಸಿದೆ ಎಂದು Freeze Shield ಸೂಚಿಸುವುದಿಲ್ಲ.",
    colCaseId: "ಪ್ರಕರಣ ID",
    colTxn: "ಸಂಬಂಧಿತ TXN",
    colAmount: "ತಡೆಹಿಡಿದ ಮೊತ್ತ",
    colStatus: "ಸ್ಥಿತಿ",
    colDocs: "ದಾಖಲೆಗಳು",
    colPending: "ಬಾಕಿ ಕ್ರಮಗಳು",
    colUpdated: "ಕೊನೆಯ ನವೀಕರಣ",
    none: "ಯಾವುದೂ ಇಲ್ಲ",
    updateStatus: "ಪ್ರಕರಣದ ಸ್ಥಿತಿ ನವೀಕರಿಸಿ",
    timelineTitle: "ಪ್ರಕರಣದ ಬದಲಾವಣೆ ಟೈಮ್‌ಲೈನ್",
  },
};

const CASE_STATUSES = [
  "New",
  "Under Review",
  "Evidence Collection",
  "Case File Ready",
  "Awaiting Merchant Approval",
  "Submitted by Merchant",
  "Resolved",
  "Additional Information Required",
];

export function CaseTrackingPage({
  refreshKey,
  language = "en",
}: {
  refreshKey: number;
  language?: LanguageCode;
}) {
  const copy = TRACKING_COPY[language];
  const [cases, setCases] = useState<CaseSummaryItem[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newCase, setNewCase] = useState({
    title: "",
    freeze_amount: "",
    bank_name: "",
    notice_ref: "",
    authority_name: "",
    merchant_explanation: "",
  });

  const load = () => {
    setLoading(true);
    api
      .listCases()
      .then((list) => {
        setCases(list);
        if (list.length > 0) {
          return api.getCaseDetail(list[0].id).then(setSelected);
        } else {
          setSelected(null);
        }
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [refreshKey]);

  const handleSelect = async (id: number) => {
    const detail = await api.getCaseDetail(id);
    setSelected(detail);
  };

  const handleStatusChange = async (id: number, newStatus: string) => {
    const updated = await api.updateCase(id, { status: newStatus });
    setSelected(updated);
    setCases((prev) => prev.map((c) => (c.id === id ? { ...c, status: updated.status } : c)));
  };

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      const created = await api.createCase({
        title: newCase.title,
        freeze_amount: newCase.freeze_amount ? Number(newCase.freeze_amount) : undefined,
        bank_name: newCase.bank_name || undefined,
        notice_ref: newCase.notice_ref || undefined,
        authority_name: newCase.authority_name || undefined,
        merchant_explanation: newCase.merchant_explanation || undefined,
      });
      setShowCreate(false);
      setNewCase({
        title: "",
        freeze_amount: "",
        bank_name: "",
        notice_ref: "",
        authority_name: "",
        merchant_explanation: "",
      });
      const list = await api.listCases();
      setCases(list);
      const detail = await api.getCaseDetail(created.id);
      setSelected(detail);
    } finally {
      setCreating(false);
    }
  };

  if (loading) return <LoadingState label={copy.loading} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">{copy.title}</h2>
          <p className="text-xs text-slate-500">
            {copy.subtitle}
          </p>
        </div>
        <button
          onClick={() => setShowCreate(!showCreate)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F294A] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#173a66] cursor-pointer"
        >
          <Plus className="h-3.5 w-3.5" />
          {copy.newCaseBtn}
        </button>
      </div>

      {showCreate && (
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">{copy.createTitle}</h3>
          <form onSubmit={handleCreateCase} className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-slate-700">{copy.caseTitleLabel}</label>
              <input
                type="text"
                required
                placeholder="e.g. HDFC Bank Lien Hold — ₹4,500 UPI Payment"
                value={newCase.title}
                onChange={(e) => setNewCase({ ...newCase, title: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">{copy.holdAmountLabel}</label>
              <input
                type="number"
                min={1}
                placeholder="e.g. 4500"
                value={newCase.freeze_amount}
                onChange={(e) => setNewCase({ ...newCase, freeze_amount: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">{copy.bankNameLabel}</label>
              <input
                type="text"
                placeholder="e.g. HDFC Bank"
                value={newCase.bank_name}
                onChange={(e) => setNewCase({ ...newCase, bank_name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">{copy.noticeRefLabel}</label>
              <input
                type="text"
                placeholder="e.g. HDFC/CYBER/2026/1042"
                value={newCase.notice_ref}
                onChange={(e) => setNewCase({ ...newCase, notice_ref: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">{copy.authorityLabel}</label>
              <input
                type="text"
                placeholder="e.g. Cyber Crime Unit"
                value={newCase.authority_name}
                onChange={(e) => setNewCase({ ...newCase, authority_name: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-slate-700">{copy.expLabel}</label>
              <textarea
                rows={2}
                placeholder="Describe the genuine sale/service for this transaction..."
                value={newCase.merchant_explanation}
                onChange={(e) => setNewCase({ ...newCase, merchant_explanation: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
              />
            </div>
            <div className="sm:col-span-2 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
              >
                {copy.cancel}
              </button>
              <button
                type="submit"
                disabled={creating}
                className="rounded-lg bg-[#0F294A] px-4 py-1.5 text-xs font-medium text-white hover:bg-[#173a66] disabled:opacity-60 cursor-pointer"
              >
                {creating ? copy.creating : copy.createSubmit}
              </button>
            </div>
          </form>
        </Card>
      )}

      <div className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-white p-3.5 text-xs text-slate-600">
        <Info className="h-4 w-4 shrink-0 text-[#0F294A] mt-0.5" />
        <span>
          <strong className="text-slate-800">{copy.honestTitle}</strong> {copy.honestBody}
        </span>
      </div>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 uppercase tracking-wider border-b border-slate-200">
              <tr>
                <th className="px-4 py-3 font-medium">{copy.colCaseId}</th>
                <th className="px-4 py-3 font-medium">{copy.colTxn}</th>
                <th className="px-4 py-3 font-medium text-right">{copy.colAmount}</th>
                <th className="px-4 py-3 font-medium">{copy.colStatus}</th>
                <th className="px-4 py-3 font-medium">{copy.colDocs}</th>
                <th className="px-4 py-3 font-medium">{copy.colPending}</th>
                <th className="px-4 py-3 font-medium">{copy.colUpdated}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cases.map((c) => (
                <tr
                  key={c.id}
                  onClick={() => handleSelect(c.id)}
                  className={`cursor-pointer transition ${
                    selected?.id === c.id ? "bg-slate-50" : "hover:bg-slate-50/70"
                  }`}
                >
                  <td className="px-4 py-3 font-mono font-semibold text-[#0F294A]">{c.case_ref}</td>
                  <td className="px-4 py-3 font-mono text-slate-700">{c.transaction_ref || "—"}</td>
                  <td className="px-4 py-3 text-right font-semibold tabular-nums">{formatINR(c.freeze_amount)}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={c.status} />
                  </td>
                  <td className="px-4 py-3 text-slate-700">{c.documents_collected} file(s)</td>
                  <td className="px-4 py-3 text-slate-600 max-w-xs truncate">
                    {c.pending_actions.length > 0 ? c.pending_actions.join(", ") : copy.none}
                  </td>
                  <td className="px-4 py-3 text-slate-500 whitespace-nowrap">{formatDateTime(c.updated_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {selected && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          <Card className="p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900">{selected.case_ref}</h3>
              <button
                onClick={() => api.downloadCasePdf(selected.id, selected.case_ref)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
              >
                <Download className="h-3.5 w-3.5" />
                PDF
              </button>
            </div>
            <p className="text-xs text-slate-600">{selected.title}</p>
            <div>
              <label className="block text-xs font-medium text-slate-700">{copy.updateStatus}</label>
              <select
                value={selected.status}
                onChange={(e) => handleStatusChange(selected.id, e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
              >
                {CASE_STATUSES.map((st) => (
                  <option key={st} value={st}>
                    {st}
                    {st === "Submitted by Merchant" || st === "Resolved" ? " (Demo Simulation)" : ""}
                  </option>
                ))}
              </select>
            </div>
          </Card>

          <Card className="p-5 lg:col-span-2">
            <div className="flex items-center gap-2 mb-4">
              <Clock className="h-4 w-4 text-[#0F294A]" />
              <h3 className="text-sm font-semibold text-slate-900">{copy.timelineTitle}</h3>
            </div>
            <div className="relative border-l-2 border-slate-200 pl-4 space-y-4">
              {selected.timeline.map((ev: any) => (
                <div key={ev.id} className="relative">
                  <span className="absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full bg-[#0F294A] ring-4 ring-white" />
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold text-slate-900">{ev.title}</span>
                    {ev.is_simulated && (
                      <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] font-medium text-amber-800 ring-1 ring-amber-200">
                        DEMO SIMULATION
                      </span>
                    )}
                    <span className="text-[11px] text-slate-400">{formatDateTime(ev.created_at)}</span>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-600">{ev.description}</p>
                  <p className="text-[10px] text-slate-400">By {ev.actor_name}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
