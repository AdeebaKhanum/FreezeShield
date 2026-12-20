import React, { useEffect, useState } from "react";
import {
  Check,
  Download,
  FileCheck2,
  GitCompare,
  Upload,
  X,
} from "lucide-react";
import { api } from "../lib/api";
import { CaseSummaryItem, EvidenceMatch, LanguageCode } from "../types";
import { Card, LoadingState, StatusBadge, formatDateTime, formatINR } from "../components/ui";

const EVIDENCE_COPY: Record<
  LanguageCode,
  {
    title: string;
    subtitle: string;
    sampleEvidence: string;
    docType: string;
    uploading: string;
    uploadBtn: string;
    checklistTitle: string;
    checklistSub: string;
    missingTitle: string;
    noMissing: string;
    loading: string;
    kycTitle: string;
    maskedPrivacy: string;
    maskedBadge: string;
    matchingTitle: string;
    alignments: string;
    needsReview: string;
    conflicts: string;
    comparisonNote: string;
    noMatches: string;
    timelineTitle: string;
  }
> = {
  en: {
    title: "Evidence Vault & Transaction Matching",
    subtitle: "Upload invoices, bills, or Soundbox logs. Freeze Shield compares amount, date, and reference IDs—never claiming legal proof of innocence.",
    sampleEvidence: "Sample evidence:",
    docType: "Document Type",
    uploading: "Extracting & matching against transactions...",
    uploadBtn: "Upload Document (PDF, PNG, JPG, TXT)",
    checklistTitle: "Case document checklist",
    checklistSub: "Upload status only; a collected document is not independently authenticated.",
    missingTitle: "Missing from the current case file",
    noMissing: "No missing categories are recorded in this checklist. This does not confirm that the case is complete.",
    loading: "Loading evidence matches...",
    kycTitle: "Merchant KYC Documents",
    maskedPrivacy: "Masked for privacy",
    maskedBadge: "Masked",
    matchingTitle: "Document-to-Transaction Matching Results",
    alignments: "Potential alignments",
    needsReview: "Needs review / unmatched",
    conflicts: "Record conflicts",
    comparisonNote: "These are automated comparisons, not proof or verification. A high score is not a probability. Review the source values below; only your explicit review changes the merchant-review status.",
    noMatches: "No transaction comparisons are available yet. Upload a supporting document to compare it with a transaction.",
    timelineTitle: "Visual Evidence Timeline",
  },
  hi: {
    title: "सबूत संग्रह और लेन-देन मिलान",
    subtitle: "बिक्री बिल, खरीद रसीद या Soundbox लॉग अपलोड करें। Freeze Shield राशि, तारीख और संदर्भ ID का मिलान करता है।",
    sampleEvidence: "नमूना सबूत:",
    docType: "दस्तावेज़ का प्रकार",
    uploading: "टेक्स्ट निकाला जा रहा है और लेन-देन से मिलान हो रहा है...",
    uploadBtn: "दस्तावेज़ अपलोड करें (PDF, PNG, JPG, TXT)",
    checklistTitle: "केस दस्तावेज़ चेकलिस्ट",
    checklistSub: "केवल अपलोड स्थिति; एकत्रित दस्तावेज़ स्वतंत्र रूप से प्रमाणित नहीं है।",
    missingTitle: "वर्तमान केस फ़ाइल से गायब दस्तावेज़",
    noMissing: "इस चेकलिस्ट में कोई श्रेणी बाकी नहीं है। यह केस पूर्ण होने की पुष्टि नहीं करता।",
    loading: "सबूत मिलान लोड हो रहा है...",
    kycTitle: "व्यापारी KYC दस्तावेज़",
    maskedPrivacy: "गोपनीयता के लिए मास्क किया गया",
    maskedBadge: "मास्क्ड",
    matchingTitle: "दस्तावेज़-से-लेन-देन मिलान परिणाम",
    alignments: "संभावित मिलान",
    needsReview: "समीक्षा आवश्यक / अमिलान",
    conflicts: "रिकॉर्ड विरोधाभास",
    comparisonNote: "ये स्वचालित तुलनाएँ हैं, कानूनी प्रमाण नहीं। नीचे दिए गए स्रोत मानों की समीक्षा करें; केवल आपकी पुष्टि से स्थिति बदलती है।",
    noMatches: "अभी कोई लेन-देन तुलना उपलब्ध नहीं है। तुलना करने के लिए एक सहायक दस्तावेज़ अपलोड करें।",
    timelineTitle: "विज़ुअल सबूत टाइमलाइन",
  },
  kn: {
    title: "ಸಾಕ್ಷ್ಯ ಸಂಗ್ರಹ ಮತ್ತು ವಹಿವಾಟು ಹೊಂದಾಣಿಕೆ",
    subtitle: "ಇನ್‌ವಾಯ್ಸ್, ಬಿಲ್ ಅಥವಾ Soundbox ಲಾಗ್‌ಗಳನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ. Freeze Shield ಮೊತ್ತ, ದಿನಾಂಕ ಮತ್ತು ಉಲ್ಲೇಖ ID ಗಳನ್ನು ಹೋಲಿಸುತ್ತದೆ.",
    sampleEvidence: "ಮಾದರಿ ಸಾಕ್ಷ್ಯ:",
    docType: "ದಾಖಲೆಯ ಪ್ರಕಾರ",
    uploading: "ಪಠ್ಯವನ್ನು ತೆಗೆದು ವಹಿವಾಟುಗಳೊಂದಿಗೆ ಹೊಂದಿಸಲಾಗುತ್ತಿದೆ...",
    uploadBtn: "ದಾಖಲೆ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ (PDF, PNG, JPG, TXT)",
    checklistTitle: "ಪ್ರಕರಣದ ದಾಖಲೆ ಪರಿಶೀಲನಾ ಪಟ್ಟಿ",
    checklistSub: "ಅಪ್‌ಲೋಡ್ ಸ್ಥಿತಿ ಮಾತ್ರ; ಸಂಗ್ರಹಿಸಿದ ದಾಖಲೆ ಸ್ವತಂತ್ರವಾಗಿ ದೃಢೀಕರಿಸಲ್ಪಟ್ಟಿಲ್ಲ.",
    missingTitle: "ಪ್ರಸ್ತುತ ಪ್ರಕರಣದ ಕಡತದಲ್ಲಿ ಬಾಕಿ ಇರುವವು",
    noMissing: "ಈ ಪಟ್ಟಿಯಲ್ಲಿ ಯಾವುದೇ ಬಾಕಿ ವರ್ಗಗಳಿಲ್ಲ.",
    loading: "ಸಾಕ್ಷ್ಯ ಹೊಂದಾಣಿಕೆಗಳನ್ನು ಲೋಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ...",
    kycTitle: "ವ್ಯಾಪಾರಿ KYC ದಾಖಲೆಗಳು",
    maskedPrivacy: "ಗೌಪ್ಯತೆಗಾಗಿ ಮಾಸ್ಕ್ ಮಾಡಲಾಗಿದೆ",
    maskedBadge: "ಮಾಸ್ಕ್ಡ್",
    matchingTitle: "ದಾಖಲೆ-ವಹಿವಾಟು ಹೊಂದಾಣಿಕೆ ಫಲಿತಾಂಶಗಳು",
    alignments: "ಸಂಭಾವ್ಯ ಹೊಂದಾಣಿಕೆಗಳು",
    needsReview: "ಪರಿಶೀಲನೆ ಅಗತ್ಯ / ಹೊಂದಾಣಿಕೆಯಾಗಿಲ್ಲ",
    conflicts: "ದಾಖಲೆ ವ್ಯತ್ಯಾಸಗಳು",
    comparisonNote: "ಇವು ಸ್ವಯಂಚಾಲಿತ ಹೋಲಿಕೆಗಳು, ಕಾನೂನು ಪುರಾವೆಯಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗಿನ ಮೌಲ್ಯಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
    noMatches: "ಇನ್ನೂ ಯಾವುದೇ ವಹಿವಾಟು ಹೋಲಿಕೆಗಳು ಲಭ್ಯವಿಲ್ಲ. ಹೋಲಿಸಲು ದಾಖಲೆಯನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
    timelineTitle: "ದೃಶ್ಯ ಸಾಕ್ಷ್ಯ ಟೈಮ್‌ಲೈನ್",
  },
};

const DOC_TYPES = [
  { value: "sales_invoice", label: "Sales Invoice" },
  { value: "purchase_bill", label: "Purchase Bill" },
  { value: "upi_statement", label: "UPI Transaction Statement" },
  { value: "bank_statement", label: "Bank Statement" },
  { value: "merchant_kyc", label: "Merchant KYC (PAN / Aadhaar)" },
  { value: "payment_screenshot", label: "Payment Screenshot" },
  { value: "soundbox_record", label: "Paytm Soundbox Record (Simulated)" },
];

const COMPARISON_LABELS: Record<string, string> = {
  transaction_ref: "Transaction reference",
  amount: "Amount",
  date: "Date",
  payer_or_customer: "Payer / customer",
  merchant: "Merchant name",
};

function comparisonState(check: EvidenceMatch["comparison_details"][string]) {
  if (check.state) return check.state;
  if (check.matched === true) return "matched";
  if (check.matched === "partial") return "partial";
  return "missing";
}

function canConfirmAlignment(match: EvidenceMatch) {
  const details = match.comparison_details ?? {};
  const reference = details.transaction_ref;
  const amount = details.amount;
  const date = details.date;
  return (
    match.match_status === "Matched" &&
    reference?.matched === true &&
    amount?.matched === true &&
    !Object.values(details).some(
      (check) => comparisonState(check) === "conflict" || check.matched === "partial"
    ) &&
    !(date?.doc !== null && date?.doc !== undefined && date.matched !== true)
  );
}

export function EvidenceVaultPage({
  refreshKey,
  language = "en",
}: {
  refreshKey: number;
  language?: LanguageCode;
}) {
  const copy = EVIDENCE_COPY[language];
  const [matches, setMatches] = useState<EvidenceMatch[]>([]);
  const [cases, setCases] = useState<CaseSummaryItem[]>([]);
  const [caseReport, setCaseReport] = useState<any>(null);
  const [selectedCaseId, setSelectedCaseId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [docType, setDocType] = useState("sales_invoice");
  const [uploading, setUploading] = useState(false);
  const [samples, setSamples] = useState<{ filename: string; size_bytes: number }[]>([]);
  const [kycDocs, setKycDocs] = useState<any[]>([]);
  const [uploadSuccess, setUploadSuccess] = useState("");
  const [error, setError] = useState("");

  const load = async (requestedCaseId: number | null = selectedCaseId) => {
    setLoading(true);
    try {
      const [s, caseList, allKyc] = await Promise.all([
        api.listSampleDocs(),
        api.listCases(),
        api.listDocuments("merchant_kyc"),
      ]);
      const activeCase =
        caseList.find((item: CaseSummaryItem) => item.id === requestedCaseId) ??
        caseList.find((item: CaseSummaryItem) => item.status !== "Resolved" && item.documents_collected > 0) ??
        caseList.find((item: CaseSummaryItem) => item.status !== "Resolved") ??
        caseList[0];
      const [m, report] = activeCase
        ? await Promise.all([
            api.listMatches(activeCase.id),
            api.getCaseDetail(activeCase.id),
          ])
        : [[], null];
      setMatches(m);
      setSamples(s);
      setCases(caseList);
      setCaseReport(report);
      setKycDocs(
        (allKyc || []).filter(
          (d: any) => !activeCase || d.case_id === activeCase.id || d.case_id === null,
        ),
      );
      setSelectedCaseId(activeCase?.id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evidence records could not be loaded.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(null);
  }, [refreshKey]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setUploadSuccess("");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("doc_type", docType);
      if (selectedCaseId !== null) fd.append("case_id", String(selectedCaseId));
      const uploaded = await api.uploadDocument(fd);
      setUploadSuccess(
        uploaded?.ai_explanation
          ? `Uploaded '${file.name}': ${uploaded.ai_explanation}`
          : `Uploaded and analysed '${file.name}'.`,
      );
      await load(selectedCaseId);
    } catch (err: any) {
      setError(err.message || "Evidence upload failed");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleCaseChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
    const id = Number(event.target.value);
    setSelectedCaseId(id);
    void load(id);
  };

  const handleDecision = async (matchId: number, decision: "confirmed" | "rejected") => {
    setError("");
    try {
      await api.confirmMatch(matchId, decision);
      setMatches((prev) =>
        prev.map((m) => (m.id === matchId ? { ...m, merchant_confirmed: decision } : m))
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "The evidence review could not be saved.");
    }
  };

  const missingChecklist = (caseReport?.checklist ?? []).filter((item: any) => !item.collected);
  const missingItems = [
    ...missingChecklist.map((item: any) => item.label),
    ...(Array.isArray(caseReport?.missing_info) ? caseReport.missing_info : []),
  ].filter((item, index, list) => typeof item === "string" && list.indexOf(item) === index);
  const unmatchedCount = matches.filter((m) =>
    m.match_status !== "Matched"
  ).length;
  const conflictCount = matches.filter((m) =>
    Object.values(m.comparison_details ?? {}).some((check) => comparisonState(check) === "conflict")
  ).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">{copy.title}</h2>
          <p className="text-xs text-slate-500">
            {copy.subtitle}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-500">{copy.sampleEvidence}</span>
          {samples
            .filter((s) => !s.filename.includes("Notice"))
            .map((s) => (
              <a
                key={s.filename}
                href={`/api/documents/samples/${s.filename}`}
                className="inline-flex max-w-full items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 break-all"
              >
                <Download className="h-3 w-3" />
                {s.filename}
              </a>
            ))}
        </div>
      </div>

      {/* Upload Box */}
      <Card className="p-5">
        <div className="flex flex-wrap items-end gap-4">
          <div className="w-full sm:w-auto sm:min-w-[220px]">
            <label className="block text-xs font-medium text-slate-700">{copy.docType}</label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              {DOC_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>
          <label className="flex w-full min-w-0 flex-1 cursor-pointer flex-wrap items-center justify-center gap-2 rounded-lg border-2 border-dashed border-slate-300 bg-slate-50 px-4 py-2.5 text-center text-xs font-medium text-slate-700 hover:border-[#0F294A] transition">
            <Upload className="h-4 w-4 text-[#0F294A]" />
            {uploading ? copy.uploading : copy.uploadBtn}
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
              onChange={handleUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>
        </div>
        {uploadSuccess && (
          <p className="mt-2 rounded-lg border border-teal-200 bg-teal-50 px-3 py-2 text-xs text-teal-800">
            {uploadSuccess}
          </p>
        )}
        {error && <p className="mt-2 text-xs text-red-600">{error}</p>}
      </Card>

      {caseReport && (
        <Card className="p-4 sm:p-5">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">{copy.checklistTitle}</h3>
              <p className="mt-0.5 break-words text-xs text-slate-500">
                {caseReport.case_ref} · {copy.checklistSub}
              </p>
            </div>
            <div className="flex min-w-0 flex-col gap-1 sm:items-end">
              {cases.length > 1 && (
                <select
                  aria-label="Evidence case context"
                  value={selectedCaseId ?? ""}
                  onChange={handleCaseChange}
                  className="max-w-full rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                >
                  {cases.map((item) => (
                    <option key={item.id} value={item.id}>{item.case_ref} · {item.status}</option>
                  ))}
                </select>
              )}
              <span className="text-xs text-slate-500">Source: case #{caseReport.id}</span>
            </div>
          </div>
          {missingItems.length > 0 ? (
            <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3">
              <p className="text-xs font-semibold text-amber-900">{copy.missingTitle}</p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs text-amber-900">
                {missingItems.map((item) => <li key={item}>{item}</li>)}
              </ul>
            </div>
          ) : (
            <p className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
              {copy.noMissing}
            </p>
          )}
        </Card>
      )}

      {loading ? (
        <LoadingState label={copy.loading} />
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          {/* Matching Cards */}
          <div className="lg:col-span-2 space-y-4">
            {kycDocs.length > 0 && (
              <Card className="p-5">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                  <h3 className="text-sm font-semibold text-slate-900">
                    {copy.kycTitle} ({kycDocs.length})
                  </h3>
                  <span className="rounded bg-teal-50 px-2 py-0.5 text-[11px] font-medium text-teal-700 border border-teal-200">
                    {copy.maskedPrivacy}
                  </span>
                </div>
                <div className="space-y-3">
                  {kycDocs.map((doc: any) => (
                    <div key={doc.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-slate-900 break-all">{doc.original_filename}</span>
                        <span className="text-[11px] text-slate-500">OCR: {doc.ocr_engine || "local"}</span>
                      </div>
                      {doc.ai_explanation && (
                        <p className="mt-1.5 text-slate-700">{doc.ai_explanation}</p>
                      )}
                      {Array.isArray(doc.extracted_fields) && doc.extracted_fields.length > 0 && (
                        <div className="mt-2 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                          {doc.extracted_fields
                            .filter((f: any) => f.field_value)
                            .map((f: any) => (
                              <div key={f.id ?? f.field_name} className="rounded bg-white px-2.5 py-1.5 border border-slate-200 flex items-center justify-between gap-2">
                                <span className="text-slate-500 capitalize">
                                  {String(f.field_name).replace(/_/g, " ")}
                                </span>
                                <span className="font-mono font-medium text-slate-800 flex items-center gap-1">
                                  {f.field_value}
                                  {f.is_masked && (
                                    <span className="rounded bg-amber-100 px-1 py-0.5 text-[9px] font-sans text-amber-800">
                                      {copy.maskedBadge}
                                    </span>
                                  )}
                                </span>
                              </div>
                            ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </Card>
            )}
            <h3 className="text-sm font-semibold text-slate-900">
              {copy.matchingTitle} ({matches.length})
            </h3>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              <div className="rounded-lg border border-slate-200 bg-white p-3">
                <p className="text-[11px] text-slate-500">{copy.alignments}</p>
                <p className="mt-1 text-lg font-semibold text-slate-900">
                  {matches.filter((m) => m.match_status === "Matched").length}
                </p>
              </div>
              <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                <p className="text-[11px] text-amber-800">{copy.needsReview}</p>
                <p className="mt-1 text-lg font-semibold text-amber-900">{unmatchedCount}</p>
              </div>
              <div className="col-span-2 rounded-lg border border-red-200 bg-red-50 p-3 sm:col-span-1">
                <p className="text-[11px] text-red-800">{copy.conflicts}</p>
                <p className="mt-1 text-lg font-semibold text-red-900">{conflictCount}</p>
              </div>
            </div>
            <p className="rounded-lg border border-blue-100 bg-blue-50 p-3 text-xs leading-relaxed text-blue-900">
              {copy.comparisonNote}
            </p>
            {matches.length === 0 && (
              <p className="rounded-lg border border-slate-200 bg-white p-4 text-xs text-slate-600">
                {copy.noMatches}
              </p>
            )}
            {matches.map((m) => (
              <Card key={m.id} className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0 flex-1">
                    <div className="flex min-w-0 flex-wrap items-center gap-2">
                      <FileCheck2 className="h-4 w-4 text-[#0F294A]" />
                      <span className="break-all text-sm font-semibold text-slate-900">{m.document_name}</span>
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600">
                        {m.doc_type.replace("_", " ")}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      Compared against <span className="break-all font-mono font-medium text-slate-800">{m.txn_ref}</span> ({formatINR(m.txn_amount)})
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={m.match_status} />
                    <span className="font-mono text-xs font-semibold text-slate-700">
                      {m.match_score}/100
                    </span>
                  </div>
                </div>

                <p className="mt-3 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-700 border border-slate-200">
                  {m.explanation}
                </p>

                <div className="mt-3 rounded-lg border border-slate-200 p-3">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-1">
                    <h4 className="text-xs font-semibold text-slate-800">Field-by-field comparison</h4>
                    <span className="text-[10px] text-slate-500">
                      Sources: document #{m.document_id} · transaction #{m.transaction_id}
                    </span>
                  </div>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {Object.entries(COMPARISON_LABELS).map(([key, label]) => {
                      const check = m.comparison_details?.[key];
                      if (!check) return null;
                      const state = comparisonState(check);
                      const stateLabel = {
                        matched: "Aligned",
                        partial: "Partial / uncertain",
                        conflict: "Conflict",
                        missing: "Not extracted",
                        not_found: "Not found",
                      }[state];
                      const value = (raw: string | number | null | undefined) => {
                        if (raw === null || raw === undefined || raw === "") return "Not available";
                        return key === "amount" && typeof raw === "number" ? formatINR(raw) : String(raw);
                      };
                      return (
                        <div
                          key={key}
                          className={`min-w-0 rounded-md border p-2 text-[11px] ${
                            state === "conflict"
                              ? "border-red-200 bg-red-50"
                              : state === "partial" || state === "missing" || state === "not_found"
                              ? "border-amber-200 bg-amber-50"
                              : "border-slate-200 bg-slate-50"
                          }`}
                        >
                          <div className="flex flex-wrap items-center justify-between gap-1">
                            <span className="font-semibold text-slate-800">{label}</span>
                            <span className={state === "conflict" ? "font-semibold text-red-800" : "text-slate-600"}>
                              {stateLabel}
                            </span>
                          </div>
                          {(check.doc !== undefined || check.txn !== undefined) && (
                            <p className="mt-1 break-all text-slate-600">
                              Document: {value(check.doc)} · Record: {value(check.txn)}
                            </p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-center gap-2 text-xs">
                    <span className="text-slate-500">Merchant review:</span>
                    <StatusBadge status={m.merchant_confirmed} />
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => handleDecision(m.id, "confirmed")}
                      disabled={!canConfirmAlignment(m)}
                      title={
                        canConfirmAlignment(m)
                          ? "Confirm record alignment after reviewing the source document"
                          : "Confirmation is unavailable until the transaction reference and amount align without unresolved conflicts"
                      }
                      className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium border cursor-pointer ${
                        m.merchant_confirmed === "confirmed"
                          ? "bg-teal-600 text-white border-teal-600"
                          : "bg-white text-teal-700 border-teal-300 hover:bg-teal-50 disabled:cursor-not-allowed disabled:opacity-50"
                      }`}
                    >
                      <Check className="h-3.5 w-3.5" />
                      Confirm alignment
                    </button>
                    <button
                      onClick={() => handleDecision(m.id, "rejected")}
                      className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs font-medium border cursor-pointer ${
                        m.merchant_confirmed === "rejected"
                          ? "bg-red-600 text-white border-red-600"
                          : "bg-white text-red-700 border-red-300 hover:bg-red-50"
                      }`}
                    >
                      <X className="h-3.5 w-3.5" />
                      Reject
                    </button>
                  </div>
                </div>
                <p className="mt-2 text-[10px] leading-relaxed text-slate-500">
                  Confirming acknowledges record alignment only; it does not authenticate the document or prove legitimacy.
                </p>
              </Card>
            ))}
          </div>

          {/* Visual Evidence Timeline */}
          <Card className="p-5 h-fit">
            <div className="flex items-center gap-2 mb-4">
              <GitCompare className="h-4 w-4 text-[#0F294A]" />
              <h3 className="text-sm font-semibold text-slate-900">{copy.timelineTitle}</h3>
            </div>
            <div className="relative border-l-2 border-slate-200 pl-4 space-y-5">
              {matches.map((m) => (
                <div key={m.id} className="relative">
                  <span
                    className={`absolute -left-[21px] top-1 h-2.5 w-2.5 rounded-full ring-4 ring-white ${
                      m.merchant_confirmed === "confirmed"
                        ? "bg-teal-600"
                        : m.merchant_confirmed === "rejected" || m.match_status === "Unmatched"
                        ? "bg-red-500"
                        : "bg-amber-500"
                    }`}
                  />
                  <p className="break-all text-xs font-semibold text-slate-900">{m.document_name}</p>
                  <p className="break-all text-[11px] text-slate-500">
                    → {m.txn_ref} · {m.match_status} · review: {m.merchant_confirmed}
                  </p>
                  <p className="text-[10px] text-slate-400 mt-0.5">{formatDateTime(m.updated_at)}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
