import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  Download,
  FileCheck,
  Sparkles,
  Save,
  AlertCircle,
} from "lucide-react";
import { api } from "../lib/api";
import { CaseSummaryItem, LanguageCode } from "../types";
import { Card, LoadingState, StatusBadge, formatINR } from "../components/ui";

const CASEFILE_COPY: Record<
  LanguageCode,
  {
    title: string;
    subtitle: string;
    downloadPdf: string;
    disclaimerTitle: string;
    disclaimerBody: string;
    sourceMapTitle: string;
    sourceMapSub: string;
    sec1: string;
    caseRef: string;
    business: string;
    account: string;
    holdAmount: string;
    sec2: string;
    txnId: string;
    amount: string;
    payer: string;
    classification: string;
    noTxn: string;
    sec3: string;
    missingFile: string;
    sec4: string;
    generating: string;
    generateAi: string;
    saveDraft: string;
    approved: string;
    approveFile: string;
    bankName: string;
    noticeRef: string;
    merchantExp: string;
    merchantExpPlaceholder: string;
    aiSummaryLabel: string;
  }
> = {
  en: {
    title: "AI Case File Generator",
    subtitle: "Review extracted facts, edit your explanation, approve the report, and download a bank-ready PDF.",
    downloadPdf: "Download Case File PDF",
    disclaimerTitle: "Merchant-Prepared Evidence Summary:",
    disclaimerBody: "This report is not an official bank or police document. Freeze Shield does not auto-submit complaints or unfreeze accounts.",
    sourceMapTitle: "Proof-to-Reply source map",
    sourceMapSub: "Source IDs link each summary claim to a case record, uploaded file, transaction row, or comparison. Uploaded files and automated matches still require human review.",
    sec1: "1. Merchant & Case",
    caseRef: "Case Ref:",
    business: "Business:",
    account: "Account:",
    holdAmount: "Hold Amount:",
    sec2: "2. Linked Transaction",
    txnId: "TXN ID:",
    amount: "Amount:",
    payer: "Payer:",
    classification: "Classification:",
    noTxn: "No transaction linked yet.",
    sec3: "3. Document Checklist",
    missingFile: "Missing from this file",
    sec4: "4. Review Fields, Merchant Explanation & AI Summary",
    generating: "Generating...",
    generateAi: "Generate AI Summary & Draft",
    saveDraft: "Save Draft",
    approved: "Approved ✓",
    approveFile: "Approve Case File",
    bankName: "Bank Name",
    noticeRef: "Notice Reference No.",
    merchantExp: "Merchant's Explanation",
    merchantExpPlaceholder: "Explain what goods/services were sold for this transaction...",
    aiSummaryLabel: "AI-Generated Case Summary (editable; preserve source citations):",
  },
  hi: {
    title: "AI केस फ़ाइल जनरेटर",
    subtitle: "निकाले गए तथ्यों की समीक्षा करें, अपना स्पष्टीकरण संपादित करें, रिपोर्ट स्वीकृत करें और बैंक-रेडी PDF डाउनलोड करें।",
    downloadPdf: "केस फ़ाइल PDF डाउनलोड करें",
    disclaimerTitle: "व्यापारी द्वारा तैयार साक्ष्य सारांश:",
    disclaimerBody: "यह रिपोर्ट आधिकारिक बैंक या पुलिस दस्तावेज़ नहीं है। Freeze Shield स्वतः शिकायत दर्ज नहीं करता या खाते अनफ्रीज़ नहीं करता।",
    sourceMapTitle: "प्रूफ़-टू-रिप्लाई स्रोत मानचित्र",
    sourceMapSub: "स्रोत ID प्रत्येक दावे को केस रिकॉर्ड, अपलोड की गई फ़ाइल, लेन-देन या मिलान से जोड़ते हैं।",
    sec1: "1. व्यापारी और केस",
    caseRef: "केस संदर्भ:",
    business: "व्यापार:",
    account: "खाता:",
    holdAmount: "रोकी गई राशि:",
    sec2: "2. जुड़ा हुआ लेन-देन",
    txnId: "TXN ID:",
    amount: "राशि:",
    payer: "भुगतानकर्ता:",
    classification: "वर्गीकरण:",
    noTxn: "अभी कोई लेन-देन जुड़ा नहीं है।",
    sec3: "3. दस्तावेज़ चेकलिस्ट",
    missingFile: "इस फ़ाइल से गायब",
    sec4: "4. फ़ील्ड समीक्षा, व्यापारी स्पष्टीकरण और AI सारांश",
    generating: "तैयार हो रहा है...",
    generateAi: "AI सारांश और मसौदा बनाएँ",
    saveDraft: "मसौदा सेव करें",
    approved: "स्वीकृत ✓",
    approveFile: "केस फ़ाइल स्वीकृत करें",
    bankName: "बैंक का नाम",
    noticeRef: "नोटिस संदर्भ संख्या",
    merchantExp: "व्यापारी का स्पष्टीकरण",
    merchantExpPlaceholder: "समझाएँ कि इस लेन-देन के लिए कौन सा सामान/सेवा बेची गई थी...",
    aiSummaryLabel: "AI द्वारा तैयार केस सारांश (संपादन योग्य):",
  },
  kn: {
    title: "AI ಪ್ರಕರಣದ ಕಡತ ಜನರೇಟರ್",
    subtitle: "ತೆಗೆದ ಸಂಗತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ, ನಿಮ್ಮ ವಿವರಣೆಯನ್ನು ಸಂಪಾದಿಸಿ, ಅನುಮೋದಿಸಿ ಮತ್ತು ಬ್ಯಾಂಕ್-ಸಿದ್ಧ PDF ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ.",
    downloadPdf: "ಪ್ರಕರಣದ ಕಡತ PDF ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ",
    disclaimerTitle: "ವ್ಯಾಪಾರಿ-ಸಿದ್ಧಪಡಿಸಿದ ಸಾಕ್ಷ್ಯ ಸಾರಾಂಶ:",
    disclaimerBody: "ಈ ವರದಿಯು ಅಧಿಕೃತ ಬ್ಯಾಂಕ್ ಅಥವಾ ಪೊಲೀಸ್ ದಾಖಲೆಯಲ್ಲ. Freeze Shield ಸ್ವಯಂಚಾಲಿತವಾಗಿ ದೂರು ಸಲ್ಲಿಸುವುದಿಲ್ಲ ಅಥವಾ ಖಾತೆ ಅನ್‌ಫ್ರೀಜ್ ಮಾಡುವುದಿಲ್ಲ.",
    sourceMapTitle: "ಪ್ರೂಫ್-ಟು-ರಿಪ್ಲೈ ಮೂಲ ನಕ್ಷೆ",
    sourceMapSub: "ಮೂಲ ID ಗಳು ಪ್ರತಿಯೊಂದು ಹೇಳಿಕೆಯನ್ನು ಪ್ರಕರಣದ ದಾಖಲೆ, ಫೈಲ್ ಅಥವಾ ವಹಿವಾಟಿಗೆ ಲಿಂಕ್ ಮಾಡುತ್ತವೆ.",
    sec1: "1. ವ್ಯಾಪಾರಿ ಮತ್ತು ಪ್ರಕರಣ",
    caseRef: "ಪ್ರಕರಣ ಉಲ್ಲೇಖ:",
    business: "ವ್ಯವಹಾರ:",
    account: "ಖಾತೆ:",
    holdAmount: "ತಡೆಹಿಡಿದ ಮೊತ್ತ:",
    sec2: "2. ಲಿಂಕ್ ಆದ ವಹಿವಾಟು",
    txnId: "TXN ID:",
    amount: "ಮೊತ್ತ:",
    payer: "ಪಾವತಿದಾರ:",
    classification: "ವರ್ಗೀಕರಣ:",
    noTxn: "ಇನ್ನೂ ಯಾವುದೇ ವಹಿವಾಟು ಲಿಂಕ್ ಆಗಿಲ್ಲ.",
    sec3: "3. ದಾಖಲೆ ಪರಿಶೀಲನಾ ಪಟ್ಟಿ",
    missingFile: "ಈ ಕಡತದಲ್ಲಿ ಬಾಕಿ ಇರುವವು",
    sec4: "4. ಕ್ಷೇತ್ರಗಳ ಪರಿಶೀಲನೆ, ವ್ಯಾಪಾರಿಯ ವಿವರಣೆ ಮತ್ತು AI ಸಾರಾಂಶ",
    generating: "ರಚಿಸಲಾಗುತ್ತಿದೆ...",
    generateAi: "AI ಸಾರಾಂಶ ಮತ್ತು ಕರಡು ರಚಿಸಿ",
    saveDraft: "ಕರಡು ಉಳಿಸಿ",
    approved: "ಅನುಮೋದಿಸಲಾಗಿದೆ ✓",
    approveFile: "ಪ್ರಕರಣದ ಕಡತ ಅನುಮೋದಿಸಿ",
    bankName: "ಬ್ಯಾಂಕ್ ಹೆಸರು",
    noticeRef: "ನೋಟಿಸ್ ಉಲ್ಲೇಖ ಸಂಖ್ಯೆ",
    merchantExp: "ವ್ಯಾಪಾರಿಯ ವಿವರಣೆ",
    merchantExpPlaceholder: "ಈ ವಹಿವಾಟಿಗೆ ಯಾವ ಸರಕು/ಸೇವೆಗಳನ್ನು ಮಾರಾಟ ಮಾಡಲಾಗಿದೆ ಎಂಬುದನ್ನು ವಿವರಿಸಿ...",
    aiSummaryLabel: "AI-ರಚಿಸಿದ ಪ್ರಕರಣ ಸಾರಾಂಶ (ಸಂಪಾದಿಸಬಹುದು):",
  },
};

export function CaseFileGeneratorPage({
  refreshKey,
  language = "en",
}: {
  refreshKey: number;
  language?: LanguageCode;
}) {
  const copy = CASEFILE_COPY[language];
  const [cases, setCases] = useState<CaseSummaryItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [report, setReport] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [aiError, setAiError] = useState("");

  const [summary, setSummary] = useState("");
  const [explanation, setExplanation] = useState("");
  const [draft, setDraft] = useState("");
  const [noticeRef, setNoticeRef] = useState("");
  const [bankName, setBankName] = useState("");

  useEffect(() => {
    setLoading(true);
    api
      .listCases()
      .then((list) => {
        setCases(list);
        if (list.length > 0) {
          const preferredCase =
            list.find((item) => ["New", "Evidence Collection", "Awaiting Merchant Approval"].includes(item.status)) ??
            list[0];
          const firstId = preferredCase.id;
          setSelectedId(firstId);
          return api.getCaseDetail(firstId).then((rep) => {
            setReport(rep);
            setSummary(rep.ai_summary || "");
            setExplanation(rep.merchant_explanation || "");
            setDraft(rep.suggested_response_draft || "");
            setNoticeRef(rep.notice_ref || "");
            setBankName(rep.bank_name || "");
          });
        }
      })
      .finally(() => setLoading(false));
  }, [refreshKey]);

  const selectCase = async (id: number) => {
    setSelectedId(id);
    const rep = await api.getCaseDetail(id);
    setReport(rep);
    setSummary(rep.ai_summary || "");
    setExplanation(rep.merchant_explanation || "");
    setDraft(rep.suggested_response_draft || "");
    setNoticeRef(rep.notice_ref || "");
    setBankName(rep.bank_name || "");
  };

  const handleGenerateAi = async () => {
    if (!selectedId) return;
    setGenerating(true);
    setAiError("");
    try {
      await api.updateCase(selectedId, {
        merchant_explanation: explanation,
        notice_ref: noticeRef,
        bank_name: bankName,
      });
      const updated = await api.generateCaseSummary(selectedId);
      setReport(updated);
      setSummary(updated.ai_summary || "");
      setDraft(updated.suggested_response_draft || "");
    } catch (err) {
      setAiError(err instanceof Error ? err.message : "The AI summary and draft could not be generated.");
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveAndApprove = async (approve: boolean) => {
    if (!selectedId) return;
    setSaving(true);
    try {
      const updated = await api.updateCase(selectedId, {
        merchant_explanation: explanation,
        ai_summary: summary,
        suggested_response_draft: draft,
        notice_ref: noticeRef,
        bank_name: bankName,
        case_file_approved: approve,
      });
      setReport(updated);
    } finally {
      setSaving(false);
    }
  };

  const [creatingFirst, setCreatingFirst] = useState(false);
  const [firstTitle, setFirstTitle] = useState("");
  const [firstAmount, setFirstAmount] = useState("");
  const [firstBank, setFirstBank] = useState("");

  const handleCreateFirstCase = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreatingFirst(true);
    try {
      const created = await api.createCase({
        title: firstTitle,
        freeze_amount: firstAmount ? Number(firstAmount) : undefined,
        bank_name: firstBank || undefined,
      });
      const list = await api.listCases();
      setCases(list);
      await selectCase(created.id);
    } finally {
      setCreatingFirst(false);
    }
  };

  if (loading) return <LoadingState label="Loading case file builder..." />;
  if (!report) {
    return (
      <Card className="p-6 max-w-xl space-y-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Create Your First Case File</h2>
          <p className="mt-1 text-xs text-slate-500">
            No freeze cases exist for your account yet. Create a case below to generate an AI summary, draft response letter, and bank-ready PDF.
          </p>
        </div>
        <form onSubmit={handleCreateFirstCase} className="space-y-3">
          <div>
            <label className="block text-xs font-medium text-slate-700">Case Title *</label>
            <input
              type="text"
              required
              placeholder="e.g. Bank Lien Hold — ₹5,000 UPI Payment"
              value={firstTitle}
              onChange={(e) => setFirstTitle(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-medium text-slate-700">Hold Amount (₹)</label>
              <input
                type="number"
                min={1}
                placeholder="e.g. 5000"
                value={firstAmount}
                onChange={(e) => setFirstAmount(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Bank Name</label>
              <input
                type="text"
                placeholder="e.g. HDFC Bank"
                value={firstBank}
                onChange={(e) => setFirstBank(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={creatingFirst}
            className="rounded-lg bg-[#0F294A] px-4 py-2 text-xs font-medium text-white hover:bg-[#173a66] disabled:opacity-60 cursor-pointer"
          >
            {creatingFirst ? "Creating..." : "Create Case & Open Builder"}
          </button>
        </form>
      </Card>
    );
  }

  const missingItems = [
    ...(report.checklist ?? [])
      .filter((item: any) => !item.collected)
      .map((item: any) => item.label),
    ...(Array.isArray(report.missing_info) ? report.missing_info : []),
  ].filter((item, index, list) => typeof item === "string" && list.indexOf(item) === index);

  return (
    <div className="space-y-6">
      <div className="flex min-w-0 flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">{copy.title}</h2>
          <p className="text-xs text-slate-500">
            {copy.subtitle}
          </p>
        </div>
        <div className="flex min-w-0 flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
          <select
            value={selectedId ?? ""}
            onChange={(e) => selectCase(Number(e.target.value))}
            className="w-full min-w-0 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium sm:max-w-[340px]"
          >
            {cases.map((c) => (
              <option key={c.id} value={c.id}>
                {c.case_ref} — {c.title}
              </option>
            ))}
          </select>
          <button
            onClick={() => api.downloadCasePdf(report.id, report.case_ref)}
            className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#0F294A] px-4 py-2 text-xs font-medium text-white hover:bg-[#173a66] cursor-pointer sm:w-auto"
          >
            <Download className="h-3.5 w-3.5" />
            {copy.downloadPdf}
          </button>
        </div>
      </div>

      {/* Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-900">
        <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" />
        <div>
          <span className="font-semibold">{copy.disclaimerTitle}</span> {copy.disclaimerBody}
        </div>
      </div>

      <Card className="p-4 sm:p-5">
        <h3 className="text-sm font-semibold text-slate-900">{copy.sourceMapTitle}</h3>
        <p className="mt-1 text-xs leading-relaxed text-slate-600">
          {copy.sourceMapSub}
        </p>
        <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
          <div className="min-w-0 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
            <p className="font-semibold text-slate-800">[case:{report.id}] · {report.case_ref}</p>
            <p className="mt-1 break-words text-slate-600">Case status: {report.status}</p>
          </div>
          <div className="min-w-0 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
            <p className="break-words font-semibold text-slate-800">
              [merchant:{report.merchant.id}] · {report.merchant.business_name}
            </p>
            <p className="mt-1 break-words text-slate-600">Merchant profile record; verify details before use.</p>
          </div>
          <div className="min-w-0 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
            {report.transaction ? (
              <>
                <p className="break-all font-semibold text-slate-800">
                  [transaction:{report.transaction.id}] · {report.transaction.txn_ref}
                </p>
                <p className="mt-1 text-slate-600">Record amount: {formatINR(report.transaction.amount)}</p>
                {report.transaction.is_simulated && (
                  <p className="mt-1 font-medium text-amber-800">Simulated prototype record; not a live payment feed.</p>
                )}
              </>
            ) : (
              <p className="text-slate-600">No transaction is linked to this case.</p>
            )}
          </div>
          {(report.documents ?? []).map((document: any) => (
            <div key={document.id} className="min-w-0 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
              <p className="break-all font-semibold text-slate-800">
                [document:{document.id}] · {document.original_filename}
              </p>
              <p className="mt-1 break-words text-slate-600">
                {document.doc_type.replace(/_/g, " ")} · uploaded evidence; review the original file and extracted fields.
              </p>
            </div>
          ))}
          {(report.evidence_matches ?? []).map((match: any) => (
            <div key={match.id} className="min-w-0 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs">
              <p className="break-all font-semibold text-slate-800">[evidence_match:{match.id}] · {match.match_status}</p>
              <p className="mt-1 break-words text-slate-700">
                Document #{match.document_id} → transaction #{match.transaction_id}; merchant review: {match.merchant_confirmed}.
                Automated comparison is not proof of legitimacy.
              </p>
            </div>
          ))}
        </div>
      </Card>

      {/* Top Summary Grid */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Card className="p-5 space-y-2 text-xs">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">{copy.sec1}</h3>
            <StatusBadge status={report.status} />
          </div>
          <p className="break-all"><span className="text-slate-500">{copy.caseRef}</span> <span className="font-mono font-semibold">{report.case_ref}</span></p>
          <p><span className="text-slate-500">{copy.business}</span> {report.merchant.business_name} ({report.merchant.owner_name})</p>
          <p><span className="text-slate-500">{copy.account}</span> {report.merchant.bank_name} ({report.merchant.masked_bank_account})</p>
          <p><span className="text-slate-500">{copy.holdAmount}</span> {formatINR(report.freeze_amount)}</p>
        </Card>

        <Card className="p-5 space-y-2 text-xs">
          <h3 className="text-sm font-semibold text-slate-900">{copy.sec2}</h3>
          {report.transaction ? (
            <>
              <p className="break-all"><span className="text-slate-500">{copy.txnId}</span> <span className="font-mono font-semibold">{report.transaction.txn_ref}</span></p>
              <p><span className="text-slate-500">{copy.amount}</span> {formatINR(report.transaction.amount)}</p>
              <p className="break-words"><span className="text-slate-500">{copy.payer}</span> {report.transaction.payer_name} (<span className="break-all">{report.transaction.payer_id}</span>)</p>
              <p><span className="text-slate-500">{copy.classification}</span> {report.transaction.risk_level} ({report.transaction.risk_score}/100)</p>
            </>
          ) : (
            <p className="text-slate-500">{copy.noTxn}</p>
          )}
        </Card>

        <Card className="p-5 space-y-2 text-xs">
          <h3 className="text-sm font-semibold text-slate-900">{copy.sec3}</h3>
          <ul className="space-y-1.5">
            {report.checklist.map((item: any) => (
              <li key={item.key} className="flex items-center gap-2">
                <CheckCircle2
                  className={`h-3.5 w-3.5 shrink-0 ${item.collected ? "text-teal-600" : "text-slate-300"}`}
                />
                <span className={item.collected ? "text-slate-800 font-medium" : "text-slate-500"}>
                  {item.label}
                </span>
              </li>
            ))}
          </ul>
          {missingItems.length > 0 && (
            <div className="mt-2 rounded-md border border-amber-200 bg-amber-50 p-2 text-amber-900">
              <p className="font-semibold">{copy.missingFile}</p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4">
                {missingItems.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      </div>

      {/* Editable Fields + AI Summary */}
      <Card className="p-5 space-y-4">
        {aiError && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-800">
            {aiError}
          </div>
        )}
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-slate-900">
            {copy.sec4}
          </h3>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={handleGenerateAi}
              disabled={generating}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#0F294A] bg-white px-3 py-1.5 text-xs font-medium text-[#0F294A] hover:bg-slate-50 cursor-pointer"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {generating ? copy.generating : copy.generateAi}
            </button>
            <button
              onClick={() => handleSaveAndApprove(false)}
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              <Save className="h-3.5 w-3.5" />
              {copy.saveDraft}
            </button>
            <button
              onClick={() => handleSaveAndApprove(true)}
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-teal-700 cursor-pointer"
            >
              <FileCheck className="h-3.5 w-3.5" />
              {report.case_file_approved ? copy.approved : copy.approveFile}
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 text-xs">
          <div>
            <label className="font-medium text-slate-700">{copy.bankName}</label>
            <input
              type="text"
              value={bankName}
              onChange={(e) => setBankName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5"
            />
          </div>
          <div>
            <label className="font-medium text-slate-700">{copy.noticeRef}</label>
            <input
              type="text"
              value={noticeRef}
              onChange={(e) => setNoticeRef(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5"
            />
          </div>
        </div>

        <div className="text-xs">
          <label className="font-medium text-slate-700">{copy.merchantExp}</label>
          <textarea
            rows={3}
            value={explanation}
            onChange={(e) => setExplanation(e.target.value)}
            placeholder={copy.merchantExpPlaceholder}
            className="mt-1 w-full rounded-lg border border-slate-300 p-3"
          />
        </div>

        {report.ai_summary && (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs">
            <label htmlFor="case-summary" className="font-semibold text-[#0F294A]">
              {copy.aiSummaryLabel}
            </label>
            <textarea
              id="case-summary"
              rows={8}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              className="mt-2 w-full rounded-lg border border-slate-300 bg-white p-3 text-xs leading-relaxed text-slate-700"
            />
          </div>
        )}
        {!report.ai_summary && (
          <div>
            <label htmlFor="case-summary" className="font-medium text-slate-700">Case Summary</label>
            <textarea
              id="case-summary"
              rows={6}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              placeholder="Generate a source-linked summary or enter a reviewed summary."
              className="mt-1 w-full rounded-lg border border-slate-300 p-3 text-xs"
            />
          </div>
        )}

        <div className="text-xs">
          <label className="font-medium text-slate-700">Suggested Bank Response Draft</label>
          <textarea
            rows={7}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Click 'Generate AI Summary & Draft' to create a polite bank submission letter..."
            className="mt-1 w-full rounded-lg border border-slate-300 p-3 text-[11px]"
          />
        </div>
      </Card>
    </div>
  );
}
