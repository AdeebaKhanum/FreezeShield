import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  CheckCircle2,
  ChevronRight,
  FileSearch,
  FileText,
  FolderCheck,
  Landmark,
  Shield,
  ShieldAlert,
  Store,
  Upload,
} from "lucide-react";
import { api } from "../lib/api";
import { Card, LoadingState, formatDateTime, formatINR } from "../components/ui";
import { CaseSummaryItem, LanguageCode } from "../types";

interface Props {
  onNavigate: (tab: string) => void;
  refreshKey: number;
  language: LanguageCode;
}

const DASHBOARD_COPY = {
  en: {
    loading: "Loading Paytm merchant dashboard...",
    recentRecords: "Recent payment records · last 5",
    prototypeData: "Prototype data",
    openCase: "Freeze / lien case open",
    reportedAmount: "Reported amount in case",
    noActiveCase: "No active freeze case",
    startConversation: "Start a conversation if you receive a bank notice.",
    startSimulatedCase: "Start a simulated case",
    simulatedCaseHelp: "Add a Paytm payment, upload a notice, and build a case file to test the full journey.",
    talkThrough: "Talk through a payment or bank notice",
    aiOfficer: "Your AI Case Officer",
    languages: "English, Hindi, or Kannada",
    pilotProposal: "PILOT PROPOSAL",
    startConversationButton: "Start a voice or chat conversation",
    analyseNotice: "Analyse notice",
    addEvidence: "Add evidence",
    caseFile: "Case file",
    askAi: "Ask AI",
    ocrAi: "OCR + AI",
    billsRecords: "Bills & records",
    reviewPdf: "Review PDF",
    caseProgress: "Case progress",
    nextSteps: "What has happened and what comes next",
    view: "View",
    notice: "Notice",
    evidence: "Evidence",
    review: "Review",
    support: "Support",
    importantUpdates: "Important updates",
    recentPayments: "Recent payments",
    simulatedRecords: "Simulated Paytm QR & Soundbox records",
    seeAll: "See all",
    noTransactions: "No transactions yet",
    needHelp: "Need help with this case?",
    talkToOfficer: "Talk to your AI Case Officer",
    caseStudy: "View product case study, assumptions & pilot plan",
    highRisk: "High Risk",
    needsReview: "Needs Review",
    lowRisk: "Low Risk",
  },
  hi: {
    loading: "Paytm मर्चेंट डैशबोर्ड लोड हो रहा है...",
    recentRecords: "हाल के भुगतान रिकॉर्ड · पिछले 5",
    prototypeData: "डेमो डेटा",
    openCase: "फ्रीज़ / लियन का मामला खुला है",
    reportedAmount: "मामले में बताई गई राशि",
    noActiveCase: "कोई सक्रिय फ्रीज़ मामला नहीं",
    startConversation: "बैंक का नोटिस मिलने पर बातचीत शुरू करें।",
    startSimulatedCase: "डेमो केस शुरू करें",
    simulatedCaseHelp: "पूरी प्रक्रिया आज़माने के लिए Paytm भुगतान जोड़ें, नोटिस अपलोड करें और केस फ़ाइल बनाएँ।",
    talkThrough: "भुगतान या बैंक नोटिस के बारे में बात करें",
    aiOfficer: "आपके AI केस अधिकारी",
    languages: "अंग्रेज़ी, हिंदी या कन्नड़",
    pilotProposal: "पायलट प्रस्ताव",
    startConversationButton: "आवाज़ या चैट से बातचीत शुरू करें",
    analyseNotice: "नोटिस का विश्लेषण",
    addEvidence: "सबूत जोड़ें",
    caseFile: "केस फ़ाइल",
    askAi: "AI से पूछें",
    ocrAi: "OCR + AI",
    billsRecords: "बिल और रिकॉर्ड",
    reviewPdf: "PDF देखें",
    caseProgress: "केस की प्रगति",
    nextSteps: "अब तक क्या हुआ और आगे क्या करना है",
    view: "देखें",
    notice: "नोटिस",
    evidence: "सबूत",
    review: "समीक्षा",
    support: "सहायता",
    importantUpdates: "ज़रूरी अपडेट",
    recentPayments: "हाल के भुगतान",
    simulatedRecords: "Paytm QR और Soundbox के डेमो रिकॉर्ड",
    seeAll: "सभी देखें",
    noTransactions: "अभी कोई लेन-देन नहीं",
    needHelp: "इस केस में मदद चाहिए?",
    talkToOfficer: "अपने AI केस अधिकारी से बात करें",
    caseStudy: "उत्पाद केस स्टडी, अनुमान और पायलट योजना देखें",
    highRisk: "उच्च जोखिम",
    needsReview: "समीक्षा आवश्यक",
    lowRisk: "कम जोखिम",
  },
  kn: {
    loading: "Paytm ವ್ಯಾಪಾರಿ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ಲೋಡ್ ಆಗುತ್ತಿದೆ...",
    recentRecords: "ಇತ್ತೀಚಿನ ಪಾವತಿ ದಾಖಲೆಗಳು · ಕೊನೆಯ 5",
    prototypeData: "ಮಾದರಿ ಡೇಟಾ",
    openCase: "ಫ್ರೀಜ್ / ಲಿಯನ್ ಪ್ರಕರಣ ತೆರೆಯಲಾಗಿದೆ",
    reportedAmount: "ಪ್ರಕರಣದಲ್ಲಿ ವರದಿಯಾದ ಮೊತ್ತ",
    noActiveCase: "ಸಕ್ರಿಯ ಫ್ರೀಜ್ ಪ್ರಕರಣವಿಲ್ಲ",
    startConversation: "ಬ್ಯಾಂಕ್ ನೋಟಿಸ್ ಬಂದರೆ ಸಂಭಾಷಣೆ ಆರಂಭಿಸಿ.",
    startSimulatedCase: "ಮಾದರಿ ಪ್ರಕರಣ ಆರಂಭಿಸಿ",
    simulatedCaseHelp: "ಪೂರ್ಣ ಪ್ರಕ್ರಿಯೆಯನ್ನು ಪರೀಕ್ಷಿಸಲು Paytm ಪಾವತಿ ಸೇರಿಸಿ, ನೋಟಿಸ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಮತ್ತು ಪ್ರಕರಣದ ಕಡತ ರಚಿಸಿ.",
    talkThrough: "ಪಾವತಿ ಅಥವಾ ಬ್ಯಾಂಕ್ ನೋಟಿಸ್ ಕುರಿತು ಮಾತನಾಡಿ",
    aiOfficer: "ನಿಮ್ಮ AI ಪ್ರಕರಣ ಅಧಿಕಾರಿ",
    languages: "ಇಂಗ್ಲಿಷ್, ಹಿಂದಿ ಅಥವಾ ಕನ್ನಡ",
    pilotProposal: "ಪೈಲಟ್ ಪ್ರಸ್ತಾವನೆ",
    startConversationButton: "ಧ್ವನಿ ಅಥವಾ ಚಾಟ್ ಸಂಭಾಷಣೆ ಆರಂಭಿಸಿ",
    analyseNotice: "ನೋಟಿಸ್ ವಿಶ್ಲೇಷಿಸಿ",
    addEvidence: "ಸಾಕ್ಷ್ಯ ಸೇರಿಸಿ",
    caseFile: "ಪ್ರಕರಣದ ಕಡತ",
    askAi: "AI ಅನ್ನು ಕೇಳಿ",
    ocrAi: "OCR + AI",
    billsRecords: "ಬಿಲ್‌ಗಳು ಮತ್ತು ದಾಖಲೆಗಳು",
    reviewPdf: "PDF ಪರಿಶೀಲಿಸಿ",
    caseProgress: "ಪ್ರಕರಣದ ಪ್ರಗತಿ",
    nextSteps: "ಏನಾಗಿದೆ ಮತ್ತು ಮುಂದೇನು ಮಾಡಬೇಕು",
    view: "ನೋಡಿ",
    notice: "ನೋಟಿಸ್",
    evidence: "ಸಾಕ್ಷ್ಯ",
    review: "ಪರಿಶೀಲನೆ",
    support: "ಬೆಂಬಲ",
    importantUpdates: "ಪ್ರಮುಖ ಅಪ್‌ಡೇಟ್‌ಗಳು",
    recentPayments: "ಇತ್ತೀಚಿನ ಪಾವತಿಗಳು",
    simulatedRecords: "ಮಾದರಿ Paytm QR ಮತ್ತು Soundbox ದಾಖಲೆಗಳು",
    seeAll: "ಎಲ್ಲವನ್ನೂ ನೋಡಿ",
    noTransactions: "ಇನ್ನೂ ಯಾವುದೇ ವಹಿವಾಟುಗಳಿಲ್ಲ",
    needHelp: "ಈ ಪ್ರಕರಣದಲ್ಲಿ ಸಹಾಯ ಬೇಕೇ?",
    talkToOfficer: "ನಿಮ್ಮ AI ಪ್ರಕರಣ ಅಧಿಕಾರಿಯೊಂದಿಗೆ ಮಾತನಾಡಿ",
    caseStudy: "ಉತ್ಪನ್ನ ಕೇಸ್ ಸ್ಟಡಿ, ಅಂದಾಜುಗಳು ಮತ್ತು ಪೈಲಟ್ ಯೋಜನೆ ನೋಡಿ",
    highRisk: "ಹೆಚ್ಚಿನ ಅಪಾಯ",
    needsReview: "ಪರಿಶೀಲನೆ ಅಗತ್ಯ",
    lowRisk: "ಕಡಿಮೆ ಅಪಾಯ",
  },
} satisfies Record<LanguageCode, Record<string, string>>;

const CASE_STATUS_COPY: Record<LanguageCode, Record<string, string>> = {
  en: {},
  hi: {
    New: "नया",
    "Evidence Collection": "सबूत एकत्र किए जा रहे हैं",
    "Awaiting Merchant Approval": "व्यापारी की मंज़ूरी बाकी",
    "Case File Ready": "केस फ़ाइल तैयार",
    Resolved: "समाधान हो गया",
  },
  kn: {
    New: "ಹೊಸದು",
    "Evidence Collection": "ಸಾಕ್ಷ್ಯ ಸಂಗ್ರಹಿಸಲಾಗುತ್ತಿದೆ",
    "Awaiting Merchant Approval": "ವ್ಯಾಪಾರಿಯ ಅನುಮೋದನೆ ಬಾಕಿ",
    "Case File Ready": "ಪ್ರಕರಣದ ಕಡತ ಸಿದ್ಧವಾಗಿದೆ",
    Resolved: "ಪರಿಹರಿಸಲಾಗಿದೆ",
  },
};

const RISK_TEXT_TRANSLATIONS: Record<Exclude<LanguageCode, "en">, Record<string, string>> = {
  hi: {
    "Needs Review": "समीक्षा आवश्यक",
    "High Risk": "उच्च जोखिम",
    "Low Risk": "कम जोखिम",
    "Classified as ": "वर्गीकरण: ",
    " (score ": " (स्कोर ",
    " — not confirmed fraud. ": " — धोखाधड़ी की पुष्टि नहीं है। ",
    "Contributing factors: ": "प्रमुख कारण: ",
    "Elevated Transaction Amount": "लेन-देन की राशि अधिक",
    "First-Time Payer": "पहली बार भुगतान करने वाला",
    "Prior Refund Activity": "पहले की रिफंड गतिविधि",
    "Moderate Velocity Spike": "लेन-देन की गति में मध्यम वृद्धि",
    "Unusually Large Amount": "असामान्य रूप से बड़ी राशि",
    "Suspicious Cash-Back / Split Request": "संदिग्ध कैशबैक / भुगतान बाँटने का अनुरोध",
    "Off-Hours Pattern Deviation": "दुकान के सामान्य समय से बाहर का लेन-देन",
    "Normal transaction pattern": "सामान्य लेन-देन पैटर्न",
    "Amount, payer history, and timing align with regular store activity.": "राशि, भुगतानकर्ता का इतिहास और समय दुकान की सामान्य गतिविधि से मेल खाते हैं।",
  },
  kn: {
    "Needs Review": "ಪರಿಶೀಲನೆ ಅಗತ್ಯ",
    "High Risk": "ಹೆಚ್ಚಿನ ಅಪಾಯ",
    "Low Risk": "ಕಡಿಮೆ ಅಪಾಯ",
    "Classified as ": "ವರ್ಗೀಕರಣ: ",
    " (score ": " (ಸ್ಕೋರ್ ",
    " — not confirmed fraud. ": " — ವಂಚನೆ ಎಂದು ದೃಢಪಟ್ಟಿಲ್ಲ. ",
    "Contributing factors: ": "ಕಾರಣಗಳು: ",
    "Elevated Transaction Amount": "ಹೆಚ್ಚಿನ ವಹಿವಾಟು ಮೊತ್ತ",
    "First-Time Payer": "ಮೊದಲ ಬಾರಿಗೆ ಪಾವತಿಸುವವರು",
    "Prior Refund Activity": "ಹಿಂದಿನ ಮರುಪಾವತಿ ಚಟುವಟಿಕೆ",
    "Moderate Velocity Spike": "ವಹಿವಾಟಿನ ವೇಗದಲ್ಲಿ ಮಧ್ಯಮ ಏರಿಕೆ",
    "Unusually Large Amount": "ಅಸಾಮಾನ್ಯವಾಗಿ ದೊಡ್ಡ ಮೊತ್ತ",
    "Suspicious Cash-Back / Split Request": "ಅನುಮಾನಾಸ್ಪದ ಕ್ಯಾಶ್‌ಬ್ಯಾಕ್ / ವಿಭಜಿತ ಪಾವತಿ ವಿನಂತಿ",
    "Off-Hours Pattern Deviation": "ಅಂಗಡಿಯ ಸಾಮಾನ್ಯ ಸಮಯದ ಹೊರಗಿನ ವಹಿವಾಟು",
    "Normal transaction pattern": "ಸಾಮಾನ್ಯ ವಹಿವಾಟಿನ ಮಾದರಿ",
    "Amount, payer history, and timing align with regular store activity.": "ಮೊತ್ತ, ಪಾವತಿದಾರರ ಇತಿಹಾಸ ಮತ್ತು ಸಮಯವು ಅಂಗಡಿಯ ಸಾಮಾನ್ಯ ಚಟುವಟಿಕೆಗೆ ಹೊಂದಿಕೆಯಾಗುತ್ತವೆ.",
  },
};

function localizeRiskText(text: string, language: LanguageCode) {
  if (language === "en") return text;
  return Object.entries(RISK_TEXT_TRANSLATIONS[language]).reduce(
    (localized, [source, translated]) => localized.split(source).join(translated),
    text
  );
}

export function MerchantOverview({ onNavigate, refreshKey, language }: Props) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const copy = DASHBOARD_COPY[language];

  useEffect(() => {
    setLoading(true);
    api
      .getOverview()
      .then(setData)
      .finally(() => setLoading(false));
  }, [refreshKey]);

  if (loading || !data) return <LoadingState label={copy.loading} />;

  const { stats, recent_transactions, active_cases, alerts, merchant } = data;
  const primaryCase =
    active_cases?.find((caseItem: CaseSummaryItem) =>
      ["New", "Evidence Collection", "Awaiting Merchant Approval"].includes(caseItem.status),
    ) ??
    active_cases?.find((caseItem: CaseSummaryItem) => !caseItem.case_file_approved) ??
    active_cases?.[0];
  const hasActiveCase = Boolean(primaryCase);

  const actions = [
    {
      label: copy.analyseNotice,
      caption: copy.ocrAi,
      icon: FileSearch,
      tab: "notice",
      tone: "bg-blue-50 text-blue-700",
    },
    {
      label: copy.addEvidence,
      caption: copy.billsRecords,
      icon: Upload,
      tab: "evidence",
      tone: "bg-emerald-50 text-emerald-700",
    },
    {
      label: copy.caseFile,
      caption: copy.reviewPdf,
      icon: FileText,
      tab: "casefile",
      tone: "bg-violet-50 text-violet-700",
    },
    {
      label: copy.askAi,
      caption: "EN / हिन्दी / ಕನ್ನಡ",
      icon: Bot,
      tab: "assistant",
      tone: "bg-amber-50 text-amber-700",
    },
  ];

  return (
    <div className="-mx-4 -mt-4 pb-24 sm:-mx-6 sm:-mt-6 lg:mx-0 lg:mt-0 lg:pb-0">
      <div className="relative overflow-hidden bg-[#063b81] px-4 pb-24 pt-5 text-white sm:px-6 lg:rounded-b-3xl">
        <div className="absolute -right-16 -top-20 h-52 w-52 rounded-full bg-white/5" />
        <div className="relative flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-xl bg-white/12 ring-1 ring-white/15">
              <Store className="h-5 w-5" />
            </div>
            <div>
              <p className="text-[11px] font-medium text-blue-100">Paytm for Business</p>
              <h1 className="text-base font-bold leading-tight">{merchant.business_name}</h1>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("assistant")}
            className="grid h-10 w-10 place-items-center rounded-full bg-white/10 text-white ring-1 ring-white/15"
            aria-label="Open Freeze Shield AI"
          >
            <Bot className="h-5 w-5" />
          </button>
        </div>

        <div className="relative mt-5 flex items-end justify-between">
          <div>
            <p className="text-xs text-blue-100">{copy.recentRecords}</p>
            <p className="mt-1 text-[28px] font-bold leading-none tabular-nums">
              {formatINR(recent_transactions?.reduce((sum: number, t: any) => sum + t.amount, 0) || 0)}
            </p>
          </div>
          <span className="rounded-full bg-white/10 px-3 py-1 text-[11px] font-semibold text-blue-50 ring-1 ring-white/15">
            {copy.prototypeData}
          </span>
        </div>
      </div>

      <div className="relative z-10 mx-4 -mt-16 space-y-4 sm:mx-6 lg:mx-auto lg:max-w-5xl">
        {hasActiveCase ? (
          <button
            type="button"
            onClick={() => onNavigate("cases")}
            className="w-full rounded-2xl border border-red-100 bg-white p-4 text-left shadow-[0_12px_35px_-18px_rgba(15,41,74,.45)]"
          >
            <div className="flex items-start gap-3">
              <div className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-red-50 text-red-600">
                <ShieldAlert className="h-5 w-5" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-red-600">Freeze Shield</p>
                    <h2 className="mt-0.5 text-base font-bold text-slate-900">{copy.openCase}</h2>
                  </div>
                  <ChevronRight className="h-5 w-5 shrink-0 text-slate-400" />
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {primaryCase.bank_name || merchant.bank_name} · {primaryCase.case_ref}
                </p>
                <div className="mt-3 flex items-end justify-between border-t border-slate-100 pt-3">
                  <div>
                    <p className="text-[11px] text-slate-500">{copy.reportedAmount}</p>
                    <p className="mt-0.5 text-xl font-bold text-red-700 tabular-nums">
                      {formatINR(primaryCase.freeze_amount)}
                    </p>
                  </div>
                  <span className="rounded-full bg-amber-50 px-2.5 py-1 text-[11px] font-semibold text-amber-700">
                    {CASE_STATUS_COPY[language][primaryCase.status] || primaryCase.status}
                  </span>
                </div>
              </div>
            </div>
          </button>
        ) : (
          <div className="rounded-2xl border border-emerald-100 bg-white p-4 shadow-[0_12px_35px_-18px_rgba(15,41,74,.45)]">
            <div className="flex items-center gap-3">
              <div className="grid h-11 w-11 place-items-center rounded-xl bg-emerald-50 text-emerald-700">
                <Shield className="h-5 w-5" />
              </div>
              <div className="flex-1">
                <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-emerald-700">Freeze Shield</p>
                <p className="mt-0.5 text-sm font-bold text-slate-900">{copy.noActiveCase}</p>
                <p className="mt-0.5 text-xs text-slate-500">{copy.startConversation}</p>
              </div>
              <CheckCircle2 className="h-5 w-5 text-emerald-600" />
            </div>
          </div>
        )}

        {stats.total_transactions === 0 && (
          <Card className="border-blue-100 bg-blue-50/70 p-4">
            <div className="flex items-start gap-3">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />
              <div>
                <p className="text-sm font-bold text-slate-900">{copy.startSimulatedCase}</p>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">
                  {copy.simulatedCaseHelp}
                </p>
              </div>
            </div>
          </Card>
        )}

        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">{copy.talkThrough}</h2>
              <p className="text-[11px] text-slate-500">{copy.aiOfficer} · {copy.languages}</p>
            </div>
            <span className="rounded-full bg-blue-50 px-2 py-1 text-[10px] font-bold text-blue-700">{copy.pilotProposal}</span>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("assistant")}
            className="mb-3 flex w-full items-center justify-between rounded-xl bg-[#063b81] px-4 py-3 text-left text-white"
          >
            <span className="flex items-center gap-2 text-xs font-bold">
              <Bot className="h-4 w-4" /> {copy.startConversationButton}
            </span>
            <ArrowRight className="h-4 w-4" />
          </button>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {actions.map((action) => (
              <button
                key={action.label}
                type="button"
                onClick={() => onNavigate(action.tab)}
                className="rounded-xl border border-slate-100 bg-slate-50/70 p-3 text-left transition active:scale-[0.98]"
              >
                <div className={`grid h-9 w-9 place-items-center rounded-lg ${action.tone}`}>
                  <action.icon className="h-4 w-4" />
                </div>
                <p className="mt-2 text-xs font-bold text-slate-900">{action.label}</p>
                <p className="mt-0.5 text-[10px] leading-tight text-slate-500">{action.caption}</p>
              </button>
            ))}
          </div>
        </Card>

        <Card className="p-4">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">{copy.caseProgress}</h2>
              <p className="text-[11px] text-slate-500">{copy.nextSteps}</p>
            </div>
            {primaryCase && (
              <button type="button" onClick={() => onNavigate("cases")} className="text-xs font-bold text-blue-700">
                {copy.view}
              </button>
            )}
          </div>

          <div className="flex items-start justify-between">
            {[
              ["1", copy.notice, Boolean(primaryCase?.has_notice)],
              ["2", copy.evidence, Boolean(primaryCase?.has_evidence)],
              ["3", copy.review, Boolean(primaryCase?.case_file_approved)],
              ["4", copy.support, Boolean(primaryCase?.support_route_complete)],
            ].map(([step, label, complete], index) => (
              <React.Fragment key={String(label)}>
                {index > 0 && (
                  <div className={`mt-4 h-0.5 flex-1 ${complete ? "bg-emerald-500" : "bg-slate-200"}`} />
                )}
                <div className="flex min-w-[52px] flex-col items-center">
                  <div
                    className={`grid h-8 w-8 place-items-center rounded-full text-[11px] font-bold ${
                      complete
                        ? "bg-emerald-600 text-white"
                        : index === 0
                          ? "bg-blue-700 text-white"
                          : "bg-slate-100 text-slate-500"
                    }`}
                  >
                    {complete ? "✓" : step}
                  </div>
                  <span className="mt-1.5 text-[10px] font-medium text-slate-600">{label}</span>
                </div>
              </React.Fragment>
            ))}
          </div>
        </Card>

        {alerts?.length > 0 && (
          <Card className="overflow-hidden">
            <div className="flex items-center justify-between px-4 pb-2 pt-4">
              <h2 className="text-sm font-bold text-slate-900">{copy.importantUpdates}</h2>
              <span className="rounded-full bg-red-50 px-2 py-0.5 text-[10px] font-bold text-red-700">
                {alerts.length}
              </span>
            </div>
            <div className="divide-y divide-slate-100">
              {alerts.slice(0, 3).map((alert: any) => (
                <div key={alert.id} className="flex gap-3 px-4 py-3">
                  <div className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-amber-50 text-amber-700">
                    <AlertTriangle className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-bold text-slate-900">{localizeRiskText(alert.title, language)}</p>
                    <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-slate-500">{localizeRiskText(alert.description, language)}</p>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        )}

        <Card className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
            <div>
              <h2 className="text-sm font-bold text-slate-900">{copy.recentPayments}</h2>
              <p className="text-[10px] text-slate-500">{copy.simulatedRecords}</p>
            </div>
            <button type="button" onClick={() => onNavigate("transactions")} className="text-xs font-bold text-blue-700">
              {copy.seeAll}
            </button>
          </div>
          {recent_transactions?.length ? (
            <div className="divide-y divide-slate-100">
              {recent_transactions.slice(0, 5).map((txn: any) => (
                <button
                  type="button"
                  key={txn.id}
                  onClick={() => onNavigate("transactions")}
                  className="flex w-full items-center gap-3 px-4 py-3 text-left"
                >
                  <div className={`grid h-9 w-9 shrink-0 place-items-center rounded-full ${txn.risk_level === "High Risk" ? "bg-red-50 text-red-600" : "bg-slate-100 text-slate-600"}`}>
                    {txn.risk_level === "High Risk" ? <AlertTriangle className="h-4 w-4" /> : <Landmark className="h-4 w-4" />}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-xs font-bold text-slate-900">{txn.payer_name || txn.payer_id}</p>
                    <p className="mt-0.5 text-[10px] text-slate-500">{formatDateTime(txn.timestamp)}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs font-bold text-slate-900 tabular-nums">{formatINR(txn.amount)}</p>
                    <p className={`mt-0.5 text-[10px] font-medium ${txn.risk_level === "High Risk" ? "text-red-600" : "text-slate-500"}`}>
                      {txn.risk_level === "High Risk"
                        ? copy.highRisk
                        : txn.risk_level === "Needs Review"
                          ? copy.needsReview
                          : txn.risk_level === "Low Risk"
                            ? copy.lowRisk
                            : txn.risk_level}
                    </p>
                  </div>
                </button>
              ))}
            </div>
          ) : (
            <div className="px-4 py-8 text-center">
              <FolderCheck className="mx-auto h-5 w-5 text-slate-400" />
              <p className="mt-2 text-xs text-slate-500">{copy.noTransactions}</p>
            </div>
          )}
        </Card>

        <button
          type="button"
          onClick={() => onNavigate("assistant")}
          className="flex w-full items-center justify-between rounded-2xl bg-[#063b81] px-4 py-4 text-left text-white shadow-lg"
        >
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-xl bg-white/10">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-bold">{copy.needHelp}</p>
              <p className="mt-0.5 text-[11px] text-blue-100">{copy.talkToOfficer}</p>
            </div>
          </div>
          <ArrowRight className="h-5 w-5" />
        </button>
        <button
          type="button"
          onClick={() => onNavigate("pitch")}
          className="mx-auto block pb-2 text-[11px] font-semibold text-slate-500 underline decoration-slate-300 underline-offset-2"
        >
          {copy.caseStudy}
        </button>
      </div>
    </div>
  );
}
