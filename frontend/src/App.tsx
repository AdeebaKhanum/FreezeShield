import React, { useEffect, useState } from "react";
import {
  Activity,
  Bell,
  Bot,
  ChevronRight,
  FileSearch,
  FileText,
  FolderCheck,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Monitor,
  RotateCcw,
  Shield,
  ShieldCheck,
  Smartphone,
  X,
} from "lucide-react";
import { api, clearToken, getToken } from "./lib/api";
import { AuthUser, LanguageCode } from "./types";
import { LoginPage } from "./pages/LoginPage";
import { MerchantOverview } from "./pages/MerchantOverview";
import { TransactionsPage } from "./pages/TransactionsPage";
import { AssistantPage } from "./pages/AssistantPage";
import { NoticeAnalyserPage } from "./pages/NoticeAnalyserPage";
import { EvidenceVaultPage } from "./pages/EvidenceVaultPage";
import { CaseFileGeneratorPage } from "./pages/CaseFileGeneratorPage";
import { CaseTrackingPage } from "./pages/CaseTrackingPage";
import { AdminDashboardPage } from "./pages/AdminDashboardPage";
import { CaseStudyPage } from "./pages/CaseStudyPage";

const MERCHANT_NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "transactions", label: "Transactions", icon: Activity },
  { id: "assistant", label: "AI Case Officer", icon: Bot },
  { id: "notice", label: "Freeze Notice Analyser", icon: FileSearch },
  { id: "evidence", label: "Evidence Vault", icon: FolderCheck },
  { id: "casefile", label: "Case File Generator", icon: FileText },
  { id: "cases", label: "Case Tracking", icon: FolderKanban },
];

const SHELL_COPY: Record<LanguageCode, Record<string, string>> = {
  en: {
    overview: "Overview",
    transactions: "Transactions",
    assistant: "AI Case Officer",
    notice: "Freeze Notice Analyser",
    evidence: "Evidence Vault",
    casefile: "Case File Generator",
    cases: "Case Tracking",
    pitch: "Product Case Study",
    dashboard: "Dashboard",
    home: "Home",
    payments: "Payments",
    freezeShield: "Freeze Shield",
    bottomEvidence: "Evidence",
    myCase: "My Case",
    tagline: "“Know what's known. See what's missing. Prepare your response.”",
    resetDemo: "Reset Demo Data",
    resetting: "Resetting...",
    dataConsentOn: "Data consent: On · Manage",
    dataConsentOff: "Data consent: Off · Manage",
    mobileView: "Mobile view",
  },
  hi: {
    overview: "अवलोकन",
    transactions: "लेन-देन",
    assistant: "AI केस अधिकारी",
    notice: "फ्रीज़ नोटिस विश्लेषक",
    evidence: "सबूत संग्रह",
    casefile: "केस फ़ाइल बनाएँ",
    cases: "केस ट्रैकिंग",
    pitch: "उत्पाद केस स्टडी",
    dashboard: "डैशबोर्ड",
    home: "होम",
    payments: "भुगतान",
    freezeShield: "फ्रीज़ शील्ड",
    bottomEvidence: "सबूत",
    myCase: "मेरा केस",
    tagline: "“जो ज्ञात है उसे जानें। जो कम है उसे देखें। अपना जवाब तैयार करें।”",
    resetDemo: "डेमो डेटा रीसेट करें",
    resetting: "रीसेट हो रहा है...",
    dataConsentOn: "डेटा सहमति: चालू · प्रबंधित करें",
    dataConsentOff: "डेटा सहमति: बंद · प्रबंधित करें",
    mobileView: "मोबाइल व्यू",
  },
  kn: {
    overview: "ಅವಲೋಕನ",
    transactions: "ವಹಿವಾಟುಗಳು",
    assistant: "AI ಪ್ರಕರಣ ಅಧಿಕಾರಿ",
    notice: "ಫ್ರೀಜ್ ನೋಟಿಸ್ ವಿಶ್ಲೇಷಣೆ",
    evidence: "ಸಾಕ್ಷ್ಯ ಸಂಗ್ರಹ",
    casefile: "ಪ್ರಕರಣದ ಕಡತ ರಚಿಸಿ",
    cases: "ಪ್ರಕರಣದ ಸ್ಥಿತಿ",
    pitch: "ಉತ್ಪನ್ನ ಕೇಸ್ ಸ್ಟಡಿ",
    dashboard: "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
    home: "ಮುಖಪುಟ",
    payments: "ಪಾವತಿಗಳು",
    freezeShield: "ಫ್ರೀಜ್ ಶೀಲ್ಡ್",
    bottomEvidence: "ಸಾಕ್ಷ್ಯ",
    myCase: "ನನ್ನ ಪ್ರಕರಣ",
    tagline: "“ತಿಳಿದಿರುವುದನ್ನು ಅರಿಯಿರಿ. ಬಾಕಿ ಇರುವುದನ್ನು ನೋಡಿ. ನಿಮ್ಮ ಉತ್ತರವನ್ನು ಸಿದ್ಧಪಡಿಸಿ.”",
    resetDemo: "ಡೆಮೊ ಡೇಟಾ ಮರುಹೊಂದಿಸಿ",
    resetting: "ಮರುಹೊಂದಿಸಲಾಗುತ್ತಿದೆ...",
    dataConsentOn: "ಡೇಟಾ ಸಮ್ಮತಿ: ಆನ್ · ನಿರ್ವಹಿಸಿ",
    dataConsentOff: "ಡೇಟಾ ಸಮ್ಮತಿ: ಆಫ್ · ನಿರ್ವಹಿಸಿ",
    mobileView: "ಮೊಬೈಲ್ ವೀಕ್ಷಣೆ",
  },
};

const AI_PROVIDER_CONSENT_MARKER = "Gemini and/or Groq providers, including as fallback";

function hasCurrentAiConsent(user: AuthUser) {
  return Boolean(
    user.dpdp_consent_at &&
      user.dpdp_purpose?.includes(AI_PROVIDER_CONSENT_MARKER),
  );
}

export default function App() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [activeTab, setActiveTab] = useState("overview");
  const [language, setLanguage] = useState<LanguageCode>("en");
  const [languageError, setLanguageError] = useState("");
  const [mobilePreview, setMobilePreview] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [resetting, setResetting] = useState(false);
  const [showNotifs, setShowNotifs] = useState(false);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [focusTransactionId, setFocusTransactionId] = useState<number | null>(null);
  const [notificationError, setNotificationError] = useState("");
  const [showConsent, setShowConsent] = useState(false);
  const [consentSaving, setConsentSaving] = useState(false);
  const [consentError, setConsentError] = useState("");
  const [resetError, setResetError] = useState("");

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setAuthChecking(false);
      return;
    }
    api
      .me()
      .then((u) => {
        setUser(u);
        setLanguage(u.preferred_language || "en");
        if (u.role === "admin") setActiveTab("admin");
        if (u.role === "merchant" && !hasCurrentAiConsent(u)) setShowConsent(true);
      })
      .catch(() => clearToken())
      .finally(() => setAuthChecking(false));
  }, []);

  useEffect(() => {
    if (user && user.role === "merchant") {
      api
        .getOverview()
        .then((ov) => setAlerts(ov.alerts || []))
        .catch(() => {});
    }
  }, [user, refreshKey]);

  const handleLogin = (u: AuthUser) => {
    setUser(u);
    setLanguage(u.preferred_language || "en");
    setShowConsent(u.role === "merchant" && !hasCurrentAiConsent(u));
    setActiveTab(u.role === "admin" ? "admin" : "overview");
  };

  const handleLogout = () => {
    clearToken();
    setUser(null);
    setShowConsent(false);
  };

  const saveConsent = async () => {
    setConsentSaving(true);
    setConsentError("");
    try {
      const consent = await api.recordConsent(true);
      setUser((current) =>
        current
          ? {
              ...current,
              dpdp_consent_at: consent.dpdp_consent_at,
              dpdp_purpose: consent.dpdp_purpose,
            }
          : current
      );
      setShowConsent(false);
    } catch (err) {
      setConsentError(err instanceof Error ? err.message : "Could not save your consent. Please try again.");
    } finally {
      setConsentSaving(false);
    }
  };

  const withdrawConsent = async () => {
    setConsentSaving(true);
    setConsentError("");
    try {
      await api.withdrawConsent();
      setUser((current) =>
        current ? { ...current, dpdp_consent_at: null, dpdp_purpose: null } : current
      );
      setShowConsent(false);
    } catch (err) {
      setConsentError(err instanceof Error ? err.message : "Could not withdraw consent. Please try again.");
    } finally {
      setConsentSaving(false);
    }
  };

  const handleLanguageChange = async (lang: LanguageCode) => {
    setLanguage(lang);
    setLanguageError("");
    try {
      await api.setLanguage(lang);
    } catch {
      setLanguageError("Language changed for this session, but your preference could not be saved.");
    }
  };

  const consentNeedsRenewal = Boolean(
    user?.dpdp_consent_at && !hasCurrentAiConsent(user),
  );

  const handleResetDemo = async () => {
    setResetting(true);
    setResetError("");
    try {
      await api.resetDemo();
      setFocusTransactionId(null);
      setShowNotifs(false);
      setNotificationError("");
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setResetError(err instanceof Error ? err.message : "Demo data could not be reset.");
    } finally {
      setResetting(false);
    }
  };

  const handleAlertClick = async (alert: any) => {
    setAlerts((current) =>
      current.map((item) =>
        item.id === alert.id ? { ...item, acknowledged: true } : item,
      ),
    );
    setFocusTransactionId(alert.transaction_id);
    setShowNotifs(false);
    setActiveTab("transactions");
    try {
      await api.acknowledgeAlert(alert.id);
    } catch (err) {
      setAlerts((current) =>
        current.map((item) =>
          item.id === alert.id ? { ...item, acknowledged: false } : item,
        ),
      );
      setNotificationError(
        err instanceof Error
          ? err.message
          : "The transaction opened, but this alert could not be marked as read.",
      );
    }
  };

  if (authChecking) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 text-sm text-slate-500">
        Loading Paytm for Business...
      </div>
    );
  }

  if (!user) {
    return <LoginPage onLogin={handleLogin} />;
  }

  const navItems =
    user.role === "admin"
      ? [{ id: "admin", label: "Admin Operations", icon: ShieldCheck }]
      : MERCHANT_NAV;

  const shellCopy = SHELL_COPY[language] ?? SHELL_COPY.en;
  const activeLabel = shellCopy[activeTab] || shellCopy.dashboard;
  const unreadAlerts = alerts.filter((a) => !a.acknowledged).length;
  const isMobilePreviewFrame = new URLSearchParams(window.location.search).get("mobilePreview") === "1";
  const mobilePreviewUrl = new URL(window.location.href);
  mobilePreviewUrl.searchParams.set("mobilePreview", "1");

  if (mobilePreview && user.role === "merchant") {
    return (
      <div className="fixed inset-0 z-[120] flex flex-col bg-slate-100 p-4 sm:p-6">
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="text-sm font-bold text-slate-900">Mobile app preview</p>
            <p className="text-xs text-slate-500">Paytm for Business · Freeze Shield</p>
          </div>
          <button
            type="button"
            onClick={() => setMobilePreview(false)}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
          >
            <Monitor className="h-4 w-4" />
            Desktop view
          </button>
        </div>
        <div className="flex min-h-0 flex-1 items-center justify-center overflow-auto py-3">
          <div
            className="overflow-hidden rounded-[2.5rem] border-[10px] border-slate-900 bg-white shadow-2xl"
            style={{
              width: "min(390px, calc(100vw - 32px))",
              height: "min(844px, calc(100vh - 112px))",
              minHeight: "540px",
            }}
          >
            <iframe
              title="Freeze Shield mobile preview"
              src={mobilePreviewUrl.toString()}
              className="h-full w-full border-0"
            />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {showConsent && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/50 p-4">
          <div role="dialog" aria-modal="true" aria-labelledby="consent-title" className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-teal-50 text-teal-700">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <h2 id="consent-title" className="text-base font-bold text-slate-900">
                  {consentNeedsRenewal
                    ? "Update your data consent"
                    : user.dpdp_consent_at
                      ? "Manage your data consent"
                      : "Your data, used only for this case"}
                </h2>
                <p className="text-xs text-slate-500">Purpose-limited data use in this prototype</p>
              </div>
            </div>
            <p className="mt-4 text-sm leading-relaxed text-slate-700">
              Freeze Shield will use your Paytm QR/Soundbox payments and uploaded bank notices to explain the hold,
              match evidence, and prepare a bank-ready case file. This data is not to be used for unrelated marketing.
            </p>
            <p className="mt-3 text-xs leading-relaxed text-slate-600">
              To generate AI responses, your chat and relevant case or transaction records, along with text extracted
              from uploaded documents, may be sent to configured Gemini and/or Groq providers, including a fallback
              provider if the primary provider fails.
            </p>
            <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
              Freeze Shield does not unfreeze accounts or act as a bank. The bank and investigating authority make the decision.
            </p>
            <p className="mt-3 text-xs leading-relaxed text-slate-600">
              Withdrawing stops new AI-assisted document analysis, case drafts, and chat. Previously uploaded documents and case records are not automatically deleted by withdrawal.
            </p>
            {consentError && <p role="alert" className="mt-3 text-xs font-medium text-red-700">{consentError}</p>}
            <div className="mt-5 flex justify-end gap-2">
              {hasCurrentAiConsent(user) ? (
                <>
                  <button
                    type="button"
                    disabled={consentSaving}
                    onClick={() => setShowConsent(false)}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                  >
                    Close
                  </button>
                  <button
                    type="button"
                    disabled={consentSaving}
                    onClick={withdrawConsent}
                    className="rounded-lg border border-red-200 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                  >
                    {consentSaving ? "Saving..." : "Withdraw consent"}
                  </button>
                </>
              ) : (
                <>
                  {!consentNeedsRenewal && (
                    <button
                      type="button"
                      onClick={() => setShowConsent(false)}
                      className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                    >
                      Continue without consent
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={consentSaving}
                    onClick={saveConsent}
                    className="rounded-lg bg-[#0F294A] px-4 py-2 text-sm font-semibold text-white hover:bg-[#173a66] disabled:opacity-50"
                  >
                    {consentSaving ? "Saving..." : consentNeedsRenewal ? "Renew consent" : "I consent"}
                  </button>
                  {consentNeedsRenewal && (
                    <button
                      type="button"
                      disabled={consentSaving}
                      onClick={withdrawConsent}
                      className="rounded-lg border border-red-200 px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                    >
                      Withdraw consent
                    </button>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      )}
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex h-screen w-64 shrink-0 flex-col overflow-hidden bg-[#0F294A] text-white transition-transform lg:static lg:translate-x-0 ${
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-white/10">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/15">
              <Shield className="h-4 w-4 text-teal-300" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight">Paytm for Business</div>
              <div className="text-[10px] text-slate-300">Freeze Shield · AI Case Officer</div>
            </div>
          </div>
          <button onClick={() => setMobileMenuOpen(false)} className="lg:hidden text-slate-300">
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  setActiveTab(item.id);
                  setMobileMenuOpen(false);
                }}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-medium transition cursor-pointer ${
                  active
                    ? "bg-white/15 text-white shadow-xs"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`}
              >
                <item.icon className="h-4 w-4 shrink-0" />
                {shellCopy[item.id] || item.label}
              </button>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-4 space-y-2.5">
          <p className="text-[11px] text-slate-300 leading-snug">
            {shellCopy.tagline}
          </p>
          {(user.email === "meena@meenastores.in" || user.email === "admin@freezeshield.in") && (
            <button
              onClick={handleResetDemo}
              disabled={resetting}
              className="flex w-full items-center justify-center gap-1.5 rounded-lg border border-white/20 bg-white/5 px-3 py-1.5 text-[11px] font-medium text-slate-200 hover:bg-white/15 cursor-pointer"
            >
              <RotateCcw className="h-3 w-3" />
              {resetting ? shellCopy.resetting : shellCopy.resetDemo}
            </button>
          )}
          {resetError && (
            <p role="alert" className="text-[10px] leading-relaxed text-red-200">
              {resetError}
            </p>
          )}
          {user.role === "merchant" && (
            <button
              type="button"
              onClick={() => {
                setConsentError("");
                setShowConsent(true);
              }}
              className="flex w-full items-center justify-center rounded-lg border border-white/20 bg-white/5 px-3 py-1.5 text-[11px] font-medium text-slate-200 hover:bg-white/15"
            >
              {user.dpdp_consent_at ? shellCopy.dataConsentOn : shellCopy.dataConsentOff}
            </button>
          )}
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navigation */}
        <header className="sticky top-0 z-30 flex items-center justify-between gap-2 border-b border-slate-200 bg-white px-3 py-3 sm:px-6">
          <div className="flex min-w-0 flex-1 items-center gap-2 sm:gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden rounded-lg border border-slate-200 p-1.5 text-slate-600"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex min-w-0 items-center gap-1.5 text-xs text-slate-500">
              <span className="max-w-[92px] truncate font-medium text-slate-700 sm:max-w-none">
                {user.role === "admin" ? "Operations" : user.merchant?.business_name || "Merchant"}
              </span>
              <ChevronRight className="h-3.5 w-3.5 shrink-0" />
              <span className="max-w-[100px] truncate font-semibold text-[#0F294A] sm:max-w-none">{activeLabel}</span>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2 sm:gap-3">
            {user.role === "merchant" && !isMobilePreviewFrame && (
              <button
                type="button"
                onClick={() => setMobilePreview(true)}
                className="hidden items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 lg:inline-flex"
                aria-label="Switch to mobile view"
              >
                <Smartphone className="h-4 w-4" />
                <span>{shellCopy.mobileView}</span>
              </button>
            )}
            {user.role === "merchant" && (
              <div className="relative">
                <select
                  value={language}
                  onChange={(e) => handleLanguageChange(e.target.value as LanguageCode)}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700"
                  title="Preferred Language"
                  aria-label="Dashboard language"
                >
                  <option value="en">EN</option>
                  <option value="hi">हिन्दी</option>
                  <option value="kn">ಕನ್ನಡ</option>
                </select>
                {languageError && (
                  <span
                    role="alert"
                    className="absolute right-0 top-full z-50 mt-1 w-64 rounded-lg border border-red-100 bg-white p-2 text-[10px] text-red-700 shadow-lg"
                  >
                    {languageError}
                  </span>
                )}
              </div>
            )}

            {/* Notifications */}
            {user.role === "merchant" && (
              <div className="relative">
                <button
                  type="button"
                  aria-label={`Notifications${unreadAlerts > 0 ? `, ${unreadAlerts} unread` : ""}`}
                  aria-expanded={showNotifs}
                  onClick={() => setShowNotifs(!showNotifs)}
                  className="relative rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 cursor-pointer"
                >
                  <Bell className="h-4 w-4" />
                  {unreadAlerts > 0 && (
                    <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-red-600 text-[10px] font-bold text-white">
                      {unreadAlerts}
                    </span>
                  )}
                </button>
                {showNotifs && (
                  <div className="fixed right-2 top-16 z-50 w-[min(20rem,calc(100vw-1rem))] rounded-xl border border-slate-200 bg-white p-3 shadow-lg sm:absolute sm:right-0 sm:top-auto sm:mt-2">
                    <div className="flex items-center justify-between pb-2 border-b border-slate-100">
                      <span className="text-xs font-semibold text-slate-900">Risk &amp; Case Alerts</span>
                      <button type="button" onClick={() => setShowNotifs(false)} className="text-xs text-slate-400">
                        Close
                      </button>
                    </div>
                    <div className="mt-2 space-y-2 max-h-60 overflow-y-auto">
                      {alerts.length === 0 ? (
                        <p className="text-xs text-slate-500 py-2">No alerts.</p>
                      ) : (
                        alerts.map((a) => (
                          <button
                            key={a.id}
                            type="button"
                            onClick={() => void handleAlertClick(a)}
                            className="w-full rounded-lg bg-slate-50 p-2.5 text-left text-xs hover:bg-blue-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-700"
                          >
                            <span className="block font-semibold text-slate-900">{a.title}</span>
                            <span className="mt-0.5 block text-slate-600">{a.description}</span>
                            <span className="mt-1 block text-[10px] font-semibold text-blue-800">Open transaction</span>
                          </button>
                        ))
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* User Profile & Sign Out */}
            <div className="flex items-center gap-2 border-l border-slate-200 pl-3">
              <div className="hidden sm:block text-right">
                <div className="text-xs font-semibold text-slate-900">{user.full_name}</div>
                <div className="text-[10px] uppercase tracking-wider text-slate-500">{user.role}</div>
              </div>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 hover:text-red-600 cursor-pointer"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="min-w-0 flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
          {notificationError && (
            <div role="alert" className="mb-4 flex items-start justify-between gap-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
              <span>{notificationError}</span>
              <button type="button" onClick={() => setNotificationError("")} className="shrink-0 font-semibold underline">
                Dismiss
              </button>
            </div>
          )}
          {user.role === "admin" ? (
            <AdminDashboardPage refreshKey={refreshKey} />
          ) : (
            <>
              {activeTab === "pitch" && <CaseStudyPage onBack={() => setActiveTab("overview")} />}
              {activeTab === "overview" && (
                <MerchantOverview onNavigate={setActiveTab} refreshKey={refreshKey} language={language} />
              )}
              {activeTab === "transactions" && (
                <TransactionsPage
                  onNavigate={setActiveTab}
                  refreshKey={refreshKey}
                  language={language}
                  focusTransactionId={focusTransactionId}
                  onFocusHandled={() => setFocusTransactionId(null)}
                />
              )}
              {activeTab === "assistant" && (
                <AssistantPage
                  key={user.dpdp_consent_at || "no-data-consent"}
                  language={language}
                  onLanguageChange={handleLanguageChange}
                  onNavigate={setActiveTab}
                  onManageConsent={() => {
                    setConsentError("");
                    setShowConsent(true);
                  }}
                />
              )}
              {activeTab === "notice" && <NoticeAnalyserPage refreshKey={refreshKey} language={language} />}
              {activeTab === "evidence" && <EvidenceVaultPage refreshKey={refreshKey} language={language} />}
              {activeTab === "casefile" && <CaseFileGeneratorPage refreshKey={refreshKey} language={language} />}
              {activeTab === "cases" && <CaseTrackingPage refreshKey={refreshKey} language={language} />}
            </>
          )}
        </main>
        {user.role === "merchant" && (
          <nav className="fixed inset-x-0 bottom-0 z-40 border-t border-slate-200 bg-white/95 px-2 pb-[env(safe-area-inset-bottom)] pt-1 shadow-[0_-8px_24px_-20px_rgba(15,41,74,.45)] backdrop-blur lg:hidden">
            <div className="grid grid-cols-5">
              {[
                { id: "overview", label: shellCopy.home, icon: LayoutDashboard },
                { id: "transactions", label: shellCopy.payments, icon: Activity },
                { id: "assistant", label: shellCopy.freezeShield, icon: Shield },
                { id: "evidence", label: shellCopy.bottomEvidence, icon: FolderCheck },
                { id: "cases", label: shellCopy.myCase, icon: FolderKanban },
              ].map((item) => {
                const active =
                  activeTab === item.id ||
                  (item.id === "assistant" && ["notice", "casefile"].includes(activeTab));
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActiveTab(item.id)}
                    className={`flex min-w-0 flex-col items-center gap-1 px-1 py-2 text-[10px] font-medium ${
                      active ? "text-[#063b81]" : "text-slate-500"
                    }`}
                  >
                    <item.icon className="h-5 w-5" strokeWidth={active ? 2.5 : 2} />
                    <span className="truncate">{item.label}</span>
                  </button>
                );
              })}
            </div>
          </nav>
        )}
      </div>
    </div>
  );
}
