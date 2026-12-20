import React, { useEffect, useState } from "react";
import { Plus, Search, X, ShieldAlert, ArrowUpDown, ExternalLink } from "lucide-react";
import { api } from "../lib/api";
import { LanguageCode, Transaction } from "../types";
import { Card, LoadingState, RiskBadge, StatusBadge, formatDateTime, formatINR } from "../components/ui";

const TXN_COPY: Record<
  LanguageCode,
  {
    title: string;
    subtitle: string;
    simulateBtn: string;
    searchPlaceholder: string;
    allRisks: string;
    highRisk: string;
    needsReview: string;
    lowRisk: string;
    allStatuses: string;
    completed: string;
    held: string;
    apply: string;
    loading: string;
    colTxnId: string;
    colDate: string;
    colAmount: string;
    colPayer: string;
    colMethod: string;
    colStatus: string;
    colRisk: string;
    colWhy: string;
    empty: string;
    amount: string;
    payer: string;
    breakdown: string;
    close: string;
    viewCase: string;
    createCase: string;
    simTitle: string;
    simSubtitle: string;
    simSubmit: string;
    simSubmitting: string;
  }
> = {
  en: {
    title: "Transaction Monitoring",
    subtitle: "Explainable rule-based risk scoring on simulated Paytm QR & Soundbox payments. High risk ≠ confirmed fraud.",
    simulateBtn: "Simulate Paytm Payment",
    searchPlaceholder: "Search by TXN ID, payer VPA, or customer name...",
    allRisks: "All Risk Levels",
    highRisk: "High Risk",
    needsReview: "Needs Review",
    lowRisk: "Low Risk",
    allStatuses: "All Statuses",
    completed: "Completed",
    held: "Held",
    apply: "Apply",
    loading: "Loading transactions...",
    colTxnId: "Transaction ID",
    colDate: "Date & Time",
    colAmount: "Amount",
    colPayer: "Payer",
    colMethod: "Method",
    colStatus: "Status",
    colRisk: "Risk Score",
    colWhy: "Why Flagged / Explanation",
    empty: "No transactions match the current search and filters.",
    amount: "Amount",
    payer: "Payer",
    breakdown: "Explainable Risk Score Breakdown",
    close: "Close",
    viewCase: "Open Case File",
    createCase: "Create Freeze Case",
    simTitle: "Simulate Paytm Payment",
    simSubtitle: "Creates a simulated prototype transaction and evaluates risk rules.",
    simSubmit: "Simulate Payment",
    simSubmitting: "Simulating...",
  },
  hi: {
    title: "लेन-देन निगरानी",
    subtitle: "सिम्युलेटेड Paytm QR और Soundbox भुगतानों पर नियम-आधारित जोखिम स्कोरिंग। उच्च जोखिम ≠ पुष्ट धोखाधड़ी।",
    simulateBtn: "Paytm भुगतान सिम्युलेट करें",
    searchPlaceholder: "TXN ID, भुगतानकर्ता VPA या ग्राहक नाम से खोजें...",
    allRisks: "सभी जोखिम स्तर",
    highRisk: "उच्च जोखिम",
    needsReview: "समीक्षा आवश्यक",
    lowRisk: "कम जोखिम",
    allStatuses: "सभी स्थितियाँ",
    completed: "पूर्ण",
    held: "रोका गया (Held)",
    apply: "लागू करें",
    loading: "लेन-देन लोड हो रहे हैं...",
    colTxnId: "लेन-देन ID",
    colDate: "दिनांक व समय",
    colAmount: "राशि",
    colPayer: "भुगतानकर्ता",
    colMethod: "माध्यम",
    colStatus: "स्थिति",
    colRisk: "जोखिम स्कोर",
    colWhy: "फ्लैग कारण / विवरण",
    empty: "वर्तमान खोज और फ़िल्टर से कोई लेन-देन नहीं मिला।",
    amount: "राशि",
    payer: "भुगतानकर्ता",
    breakdown: "जोखिम स्कोर विवरण",
    close: "बंद करें",
    viewCase: "केस फ़ाइल खोलें",
    createCase: "फ्रीज़ केस बनाएँ",
    simTitle: "Paytm भुगतान सिम्युलेट करें",
    simSubtitle: "एक सिम्युलेटेड प्रोटोटाइप लेन-देन बनाता है और जोखिम नियमों की जाँच करता है।",
    simSubmit: "भुगतान सिम्युलेट करें",
    simSubmitting: "सिम्युलेट हो रहा है...",
  },
  kn: {
    title: "ವಹಿವಾಟು ಮೇಲ್ವಿಚಾರಣೆ",
    subtitle: "ಸಿಮ್ಯುಲೇಟೆಡ್ Paytm QR ಮತ್ತು Soundbox ಪಾವತಿಗಳ ಮೇಲೆ ನಿಯಮ-ಆಧಾರಿತ ಅಪಾಯದ ಸ್ಕೋರಿಂಗ್.",
    simulateBtn: "Paytm ಪಾವತಿ ಸಿಮ್ಯುಲೇಟ್ ಮಾಡಿ",
    searchPlaceholder: "TXN ID, ಪಾವತಿದಾರರ VPA ಅಥವಾ ಗ್ರಾಹಕರ ಹೆಸರಿನಿಂದ ಹುಡುಕಿ...",
    allRisks: "ಎಲ್ಲಾ ಅಪಾಯ ಮಟ್ಟಗಳು",
    highRisk: "ಹೆಚ್ಚಿನ ಅಪಾಯ",
    needsReview: "ಪರಿಶೀಲನೆ ಅಗತ್ಯ",
    lowRisk: "ಕಡಿಮೆ ಅಪಾಯ",
    allStatuses: "ಎಲ್ಲಾ ಸ್ಥಿತಿಗಳು",
    completed: "ಪೂರ್ಣಗೊಂಡಿದೆ",
    held: "ತಡೆಹಿಡಿಯಲಾಗಿದೆ (Held)",
    apply: "ಅನ್ವಯಿಸಿ",
    loading: "ವಹಿವಾಟುಗಳನ್ನು ಲೋಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ...",
    colTxnId: "ವಹಿವಾಟು ID",
    colDate: "ದಿನಾಂಕ ಮತ್ತು ಸಮಯ",
    colAmount: "ಮೊತ್ತ",
    colPayer: "ಪಾವತಿದಾರ",
    colMethod: "ವಿಧಾನ",
    colStatus: "ಸ್ಥಿತಿ",
    colRisk: "ಅಪಾಯದ ಸ್ಕೋರ್",
    colWhy: "ಫ್ಲ್ಯಾಗ್ ಕಾರಣ / ವಿವರಣೆ",
    empty: "ಪ್ರಸ್ತುತ ಹುಡುಕಾಟ ಮತ್ತು ಫಿಲ್ಟರ್‌ಗಳಿಗೆ ಯಾವುದೇ ವಹಿವಾಟು ಕಂಡುಬಂದಿಲ್ಲ.",
    amount: "ಮೊತ್ತ",
    payer: "ಪಾವತಿದಾರ",
    breakdown: "ಅಪಾಯದ ಸ್ಕೋರ್ ವಿವರ",
    close: "ಮುಚ್ಚಿ",
    viewCase: "ಪ್ರಕರಣದ ಕಡತ ತೆರೆಯಿರಿ",
    createCase: "ಫ್ರೀಜ್ ಪ್ರಕರಣ ರಚಿಸಿ",
    simTitle: "Paytm ಪಾವತಿ ಸಿಮ್ಯುಲೇಟ್ ಮಾಡಿ",
    simSubtitle: "ಸಿಮ್ಯುಲೇಟೆಡ್ ಪ್ರೋಟೋಟೈಪ್ ವಹಿವಾಟು ರಚಿಸಿ ಅಪಾಯದ ನಿಯಮಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ.",
    simSubmit: "ಪಾವತಿ ಸಿಮ್ಯುಲೇಟ್ ಮಾಡಿ",
    simSubmitting: "ಸಿಮ್ಯುಲೇಟ್ ಆಗುತ್ತಿದೆ...",
  },
};

export function TransactionsPage({
  onNavigate,
  refreshKey,
  language = "en",
  focusTransactionId,
  onFocusHandled,
}: {
  onNavigate: (tab: string) => void;
  refreshKey: number;
  language?: LanguageCode;
  focusTransactionId: number | null;
  onFocusHandled: () => void;
}) {
  const copy = TXN_COPY[language];
  const [txns, setTxns] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [sortBy, setSortBy] = useState("timestamp");
  const [sortDir, setSortDir] = useState("desc");

  const [detail, setDetail] = useState<any>(null);
  const [error, setError] = useState("");
  const [showSimModal, setShowSimModal] = useState(false);
  const [simForm, setSimForm] = useState({
    amount: 4500,
    payer_id: "unknown.buyer@okaxis",
    payer_name: "New Customer",
    payment_method: "Paytm Soundbox",
    is_first_time_payer: true,
    refund_count_30d: 1,
    cashback_request_flag: true,
    txns_in_last_hour: 3,
  });
  const [simLoading, setSimLoading] = useState(false);

  const load = () => {
    setLoading(true);
    setError("");
    api
      .getTransactions({
        search,
        risk_level: riskFilter,
        status_filter: statusFilter,
        sort_by: sortBy,
        sort_dir: sortDir,
      })
      .then(setTxns)
      .catch((err: Error) => setError(err.message || "Transactions could not be loaded."))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [riskFilter, statusFilter, sortBy, sortDir, refreshKey]);

  useEffect(() => {
    if (focusTransactionId === null || loading) return;
    if (txns.some((txn) => txn.id === focusTransactionId)) {
      void openDetail(focusTransactionId);
    } else {
      setError("The transaction linked to this alert is not in the current filter. Clear filters and try again.");
    }
    onFocusHandled();
  }, [focusTransactionId, loading, txns]);

  const openDetail = async (id: number) => {
    setError("");
    try {
      const res = await api.getTransactionDetail(id);
      setDetail(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Transaction details could not be loaded.");
    }
  };

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSimLoading(true);
    try {
      await api.simulateTransaction(simForm);
      setShowSimModal(false);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "The simulated payment could not be recorded.");
    } finally {
      setSimLoading(false);
    }
  };

  const handleCreateCase = async (txn: Transaction) => {
    await api.createCase({
      transaction_id: txn.id,
      title: `Review Hold — ${txn.txn_ref} (${formatINR(txn.amount)})`,
      freeze_amount: txn.amount,
      merchant_explanation: `Payment received at Meena Stores from ${txn.payer_name || txn.payer_id}.`,
    });
    setDetail(null);
    onNavigate("cases");
  };

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir(sortDir === "desc" ? "asc" : "desc");
    } else {
      setSortBy(col);
      setSortDir("desc");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">{copy.title}</h2>
          <p className="text-xs text-slate-500">
            {copy.subtitle}
          </p>
        </div>
        <button
          onClick={() => setShowSimModal(true)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F294A] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#173a66] cursor-pointer"
        >
          <Plus className="h-3.5 w-3.5" />
          {copy.simulateBtn}
        </button>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder={copy.searchPlaceholder}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && load()}
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-xs focus:border-[#0F294A] focus:outline-none"
            />
          </div>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-700"
          >
            <option value="All">{copy.allRisks}</option>
            <option value="High Risk">{copy.highRisk}</option>
            <option value="Needs Review">{copy.needsReview}</option>
            <option value="Low Risk">{copy.lowRisk}</option>
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-700"
          >
            <option value="All">{copy.allStatuses}</option>
            <option value="Completed">{copy.completed}</option>
            <option value="Held">{copy.held}</option>
          </select>
          <button
            onClick={load}
            className="rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100 cursor-pointer"
          >
            {copy.apply}
          </button>
        </div>
      </Card>
      {error && <p role="alert" className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">{error}</p>}

      {/* Table */}
      <Card className="overflow-hidden">
        {loading ? (
          <LoadingState label={copy.loading} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="px-4 py-3 font-medium">{copy.colTxnId}</th>
                  <th className="px-4 py-3 font-medium cursor-pointer" onClick={() => toggleSort("timestamp")}>
                    <span className="inline-flex items-center gap-1">
                      {copy.colDate} <ArrowUpDown className="h-3 w-3" />
                    </span>
                  </th>
                  <th className="px-4 py-3 font-medium cursor-pointer text-right" onClick={() => toggleSort("amount")}>
                    <span className="inline-flex items-center gap-1">
                      {copy.colAmount} <ArrowUpDown className="h-3 w-3" />
                    </span>
                  </th>
                  <th className="px-4 py-3 font-medium">{copy.colPayer}</th>
                  <th className="px-4 py-3 font-medium">{copy.colMethod}</th>
                  <th className="px-4 py-3 font-medium">{copy.colStatus}</th>
                  <th className="px-4 py-3 font-medium cursor-pointer" onClick={() => toggleSort("risk_score")}>
                    <span className="inline-flex items-center gap-1">
                      {copy.colRisk} <ArrowUpDown className="h-3 w-3" />
                    </span>
                  </th>
                  <th className="px-4 py-3 font-medium">{copy.colWhy}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {txns.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="px-4 py-10 text-center text-xs text-slate-500">
                      {copy.empty}
                    </td>
                  </tr>
                ) : txns.map((t) => (
                  <tr
                    key={t.id}
                    onClick={() => openDetail(t.id)}
                    className="hover:bg-slate-50 cursor-pointer transition"
                  >
                    <td className="px-4 py-3 font-mono font-medium text-[#0F294A]">
                      {t.txn_ref}
                      <span className="ml-1.5 rounded bg-slate-100 px-1 py-0.5 text-[10px] font-sans text-slate-500">
                        SIM
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-600 whitespace-nowrap">{formatDateTime(t.timestamp)}</td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-900 tabular-nums">
                      {formatINR(t.amount)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">{t.payer_name || "Customer"}</div>
                      <div className="text-[11px] text-slate-400">{t.payer_id}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{t.payment_method}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={t.status} />
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <div className="flex items-center gap-2">
                        <RiskBadge level={t.risk_level} />
                        <span className="font-mono text-[11px] text-slate-500">{t.risk_score}/100</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-slate-600 max-w-xs truncate">{t.risk_explanation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Transaction Detail Modal */}
      {detail && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="flex items-start justify-between border-b border-slate-200 pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm font-bold text-[#0F294A]">
                    {detail.transaction.txn_ref}
                  </span>
                  <RiskBadge level={detail.transaction.risk_level} />
                  <StatusBadge status={detail.transaction.status} />
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {formatDateTime(detail.transaction.timestamp)} • {detail.transaction.payment_method} (Simulated Paytm Record)
                </p>
              </div>
              <button onClick={() => setDetail(null)} className="text-slate-400 hover:text-slate-600 cursor-pointer">
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-4 rounded-lg bg-slate-50 p-4 text-xs">
              <div>
                <span className="text-slate-500">{copy.amount}</span>
                <p className="text-lg font-bold text-slate-900 tabular-nums">{formatINR(detail.transaction.amount)}</p>
              </div>
              <div>
                <span className="text-slate-500">{copy.payer}</span>
                <p className="font-medium text-slate-900">
                  {detail.transaction.payer_name || "Customer"} ({detail.transaction.payer_id})
                </p>
              </div>
            </div>

            <div className="mt-4">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                {copy.breakdown} ({detail.transaction.risk_score}/100)
              </h4>
              <p className="mt-1 text-xs text-slate-600">{detail.transaction.risk_explanation}</p>
              {detail.risk_factors.length > 0 && (
                <div className="mt-3 space-y-2">
                  {detail.risk_factors.map((f: any, idx: number) => (
                    <div key={idx} className="rounded-lg border border-slate-200 p-3 text-xs">
                      <div className="flex items-center justify-between font-semibold text-slate-800">
                        <span>{f.factor}</span>
                        <span className="text-amber-700">+{f.points} pts</span>
                      </div>
                      <p className="mt-1 text-slate-600">{f.detail}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="mt-5 flex flex-wrap justify-end gap-2 border-t border-slate-200 pt-4">
              <button
                onClick={() => setDetail(null)}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 cursor-pointer"
              >
                {copy.close}
              </button>
              {detail.linked_cases.length > 0 ? (
                <button
                  onClick={() => {
                    setDetail(null);
                    onNavigate("casefile");
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F294A] px-3 py-1.5 text-xs font-medium text-white cursor-pointer"
                >
                  {copy.viewCase} ({detail.linked_cases[0].case_ref})
                  <ExternalLink className="h-3.5 w-3.5" />
                </button>
              ) : (
                <button
                  onClick={() => handleCreateCase(detail.transaction)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F294A] px-3 py-1.5 text-xs font-medium text-white cursor-pointer"
                >
                  <ShieldAlert className="h-3.5 w-3.5" />
                  {copy.createCase}
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Simulate Payment Modal */}
      {showSimModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <form
            onSubmit={handleSimulate}
            className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl space-y-4"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-slate-900">Simulate Paytm Transaction</h3>
              <button type="button" onClick={() => setShowSimModal(false)} className="text-slate-400 cursor-pointer">
                <X className="h-5 w-5" />
              </button>
            </div>
            <p className="text-xs text-slate-500">
              Test the explainable risk scoring engine by simulating a new incoming UPI payment.
            </p>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="font-medium text-slate-700">Amount (₹)</label>
                <input
                  type="number"
                  required
                  value={simForm.amount}
                  onChange={(e) => setSimForm({ ...simForm, amount: Number(e.target.value) })}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5"
                />
              </div>
              <div>
                <label className="font-medium text-slate-700">Payer VPA</label>
                <input
                  type="text"
                  required
                  value={simForm.payer_id}
                  onChange={(e) => setSimForm({ ...simForm, payer_id: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5"
                />
              </div>
              <div>
                <label className="font-medium text-slate-700">Payer Name</label>
                <input
                  type="text"
                  value={simForm.payer_name}
                  onChange={(e) => setSimForm({ ...simForm, payer_name: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5"
                />
              </div>
              <div>
                <label className="font-medium text-slate-700">Refunds (30d)</label>
                <input
                  type="number"
                  min={0}
                  value={simForm.refund_count_30d}
                  onChange={(e) => setSimForm({ ...simForm, refund_count_30d: Number(e.target.value) })}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5"
                />
              </div>
            </div>
            <div className="space-y-2 text-xs">
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={simForm.is_first_time_payer}
                  onChange={(e) => setSimForm({ ...simForm, is_first_time_payer: e.target.checked })}
                />
                First-time payer at Meena Stores
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={simForm.cashback_request_flag}
                  onChange={(e) => setSimForm({ ...simForm, cashback_request_flag: e.target.checked })}
                />
                Suspicious cash-back / split transfer flag
              </label>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowSimModal(false)}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={simLoading}
                className="rounded-lg bg-[#0F294A] px-4 py-1.5 text-xs font-medium text-white cursor-pointer"
              >
                {simLoading ? "Scoring..." : "Create & Score"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
