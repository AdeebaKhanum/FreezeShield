const TOKEN_KEY = "freeze_shield_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; user: any }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  register: (payload: {
    email: string;
    password: string;
    full_name: string;
    business_name: string;
    category: string;
    phone: string;
    address: string;
    city: string;
    state: string;
    gstin?: string;
    bank_name: string;
    account_number: string;
    upi_id?: string;
    avg_ticket_size: number;
  }) =>
    request<{ access_token: string; user: any }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  me: () => request<any>("/api/auth/me"),
  recordConsent: (accepted: boolean) =>
    request<{ dpdp_consent_at: string; dpdp_purpose: string }>("/api/auth/consent", {
      method: "POST",
      body: JSON.stringify({
        accepted,
        purpose:
          "Use my Paytm QR/Soundbox payments and uploaded bank notices to explain the freeze and prepare a case file. Configured Gemini and/or Groq providers, including as fallback, may process my chat, relevant case and transaction records, and uploaded document text. Do not use this data for unrelated marketing.",
      }),
    }),
  withdrawConsent: () =>
    request<{
      dpdp_consent_at: null;
      dpdp_purpose: null;
      voice_consent_at: null;
      voice_consent_purpose: null;
    }>("/api/auth/withdraw-consent", {
      method: "POST",
    }),
  recordVoiceConsent: () =>
    request<{ voice_consent_at: string; voice_consent_purpose: string }>("/api/auth/voice-consent", {
      method: "POST",
      body: JSON.stringify({
        accepted: true,
        purpose:
          "Use microphone audio with the browser speech-recognition service to transcribe my voice question for the Freeze Shield case conversation. Store the transcript, not raw audio.",
      }),
    }),
  setLanguage: (lang: string) =>
    request<{ preferred_language: string }>(`/api/auth/language?language=${lang}`, {
      method: "POST",
    }),
  resetDemo: () => request<{ status: string; message: string }>("/api/demo/reset", { method: "POST" }),
  getPitch: () => request<any>("/api/pitch"),

  // Merchant
  getOverview: () => request<any>("/api/merchant/overview"),
  getTransactions: (params: Record<string, string>) => {
    const qs = new URLSearchParams(params).toString();
    return request<any[]>(`/api/merchant/transactions?${qs}`);
  },
  getTransactionDetail: (id: number) => request<any>(`/api/merchant/transactions/${id}`),
  simulateTransaction: (payload: any) =>
    request<any>("/api/merchant/transactions/simulate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  acknowledgeAlert: (id: number) =>
    request<any>(`/api/merchant/alerts/${id}/acknowledge`, { method: "POST" }),

  // Documents & Evidence
  listDocuments: (docType?: string) =>
    request<any[]>(docType ? `/api/documents?doc_type=${docType}` : "/api/documents"),
  uploadDocument: (formData: FormData) =>
    request<any>("/api/documents/upload", { method: "POST", body: formData }),
  updateDocumentFields: (docId: number, updates: { field_name: string; field_value: string | null }[]) =>
    request<any>(`/api/documents/${docId}/fields`, {
      method: "PUT",
      body: JSON.stringify(updates),
    }),
  listMatches: (caseId?: number) =>
    request<any[]>(
      caseId ? `/api/documents/matches?case_id=${encodeURIComponent(caseId)}` : "/api/documents/matches"
    ),
  confirmMatch: (matchId: number, decision: "confirmed" | "rejected" | "pending") =>
    request<any>(`/api/documents/matches/${matchId}/confirm`, {
      method: "POST",
      body: JSON.stringify({ decision }),
    }),
  listSampleDocs: () => request<{ filename: string; size_bytes: number }[]>("/api/documents/samples"),

  // Cases & PDF
  listCases: () => request<any[]>("/api/cases"),
  createCase: (payload: any) =>
    request<any>("/api/cases", { method: "POST", body: JSON.stringify(payload) }),
  getCaseDetail: (id: number) => request<any>(`/api/cases/${id}`),
  generateCaseSummary: (id: number) =>
    request<any>(`/api/cases/${id}/generate-summary`, { method: "POST" }),
  updateCase: (id: number, payload: any) =>
    request<any>(`/api/cases/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  downloadCasePdf: async (id: number, caseRef: string) => {
    const token = getToken();
    const res = await fetch(`/api/cases/${id}/pdf`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("Failed to generate PDF");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `FreezeShield_${caseRef}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  },

  // Assistant
  getMessages: (caseId?: number) =>
    request<any[]>(
      caseId === undefined
        ? "/api/assistant/messages"
        : `/api/assistant/messages?case_id=${caseId}`,
    ),
  sendChat: (payload: { message: string; language: string; case_id?: number; attachments?: string[] }) =>
    request<any>("/api/assistant/chat", { method: "POST", body: JSON.stringify(payload) }),
  synthesizeSpeech: async (text: string, language: string): Promise<Blob> => {
    const token = getToken();
    const res = await fetch("/api/assistant/tts", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ text, language }),
    });
    if (!res.ok) throw new Error(`TTS failed (${res.status})`);
    return res.blob();
  },
  translateText: (text: string, language: string) =>
    request<{ translated_text: string; language: string }>("/api/assistant/translate", {
      method: "POST",
      body: JSON.stringify({ text, language }),
    }),

  // Admin
  adminOverview: () => request<any>("/api/admin/overview"),
  adminCases: () => request<any[]>("/api/admin/cases"),
  adminCaseDetail: (id: number) => request<any>(`/api/admin/cases/${id}`),
  adminReviewCase: (id: number, payload: any) =>
    request<any>(`/api/admin/cases/${id}/review`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
