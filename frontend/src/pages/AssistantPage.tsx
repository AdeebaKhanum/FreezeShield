import React, { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  Bot,
  FileSearch,
  FileText,
  FolderCheck,
  Mic,
  MicOff,
  Paperclip,
  Pause,
  Play,
  Receipt,
  Send,
  Square,
  Volume2,
  Languages,
  User as UserIcon,
} from "lucide-react";
import { api } from "../lib/api";
import { CaseSummaryItem, ChatMessage, LanguageCode } from "../types";
import { Card, formatDateTime } from "../components/ui";

const VOICE_SPEED_KEY = "freeze_shield_voice_speed";
const AUTO_SPEAK_KEY = "freeze_shield_auto_speak";
const SPEED_OPTIONS = [0.75, 0.85, 1, 1.25, 1.5] as const;

const ASSISTANT_COPY: Record<
  LanguageCode,
  {
    title: string;
    subtitle: string;
    autoSpeakOn: string;
    autoSpeakOff: string;
    listen: string;
    loading: string;
    pause: string;
    resume: string;
    stop: string;
    send: string;
    reviewing: string;
    quickActions: string;
    uploadNotice: string;
    openEvidence: string;
    generatePdf: string;
    viewTransactions: string;
    attachTitle: string;
    voiceTitle: string;
    noSpeech: string;
    micDenied: string;
    voiceFailed: string;
    voiceUnsupported: string;
    voiceConsentTitle: string;
    voiceConsentBody: string;
    notNow: string;
    allowVoice: string;
  }
> = {
  en: {
    title: "Freeze Shield AI Case Officer",
    subtitle:
      "AI guidance based on available case records and evidence. Supports English, Hindi & Kannada. Demo payment records may be simulated.",
    autoSpeakOn: "Auto-Speak: On",
    autoSpeakOff: "Auto-Speak: Off",
    listen: "Listen",
    loading: "Loading...",
    pause: "Pause",
    resume: "Resume",
    stop: "Stop",
    send: "Send",
    reviewing: "Freeze Shield AI is reviewing your case records...",
    quickActions: "Quick actions:",
    uploadNotice: "Upload Freeze Notice",
    openEvidence: "Open Evidence Vault",
    generatePdf: "Generate Case File PDF",
    viewTransactions: "Inspect Flagged Payments",
    attachTitle: "Attach notice or document",
    voiceTitle: "Voice Input",
    noSpeech: "No speech was detected. Please try speaking again.",
    micDenied: "Microphone permission was denied. Please allow microphone access or type your message.",
    voiceFailed: "Voice recognition failed. You can type your message instead.",
    voiceUnsupported: "Browser voice input is not supported in this browser; please type your question below.",
    voiceConsentTitle: "Use voice input?",
    voiceConsentBody:
      "Your browser’s speech-recognition service may process microphone audio to create a transcript. Freeze Shield stores the transcript with this chat, not raw audio. You can type instead. Voice consent is recorded separately and can be withdrawn with your case-processing consent.",
    notNow: "Not now",
    allowVoice: "Allow voice for this session",
  },
  hi: {
    title: "Freeze Shield AI केस अधिकारी",
    subtitle:
      "उपलब्ध केस रिकॉर्ड और सबूतों के आधार पर AI मार्गदर्शन। अंग्रेज़ी, हिंदी और कन्नड़ में उपलब्ध। डेमो भुगतान रिकॉर्ड सिम्युलेटेड हो सकते हैं।",
    autoSpeakOn: "ऑटो-स्पीक: चालू",
    autoSpeakOff: "ऑटो-स्पीक: बंद",
    listen: "सुनें",
    loading: "लोड हो रहा है...",
    pause: "रोकें",
    resume: "जारी रखें",
    stop: "बंद करें",
    send: "भेजें",
    reviewing: "Freeze Shield AI आपके केस रिकॉर्ड की जाँच कर रहा है...",
    quickActions: "त्वरित कार्रवाई:",
    uploadNotice: "फ्रीज़ नोटिस अपलोड करें",
    openEvidence: "सबूत संग्रह खोलें",
    generatePdf: "केस फ़ाइल PDF बनाएँ",
    viewTransactions: "फ्लैग किए गए लेन-देन देखें",
    attachTitle: "नोटिस या दस्तावेज़ संलग्न करें",
    voiceTitle: "वॉइस इनपुट",
    noSpeech: "कोई आवाज़ नहीं सुनी गई। कृपया फिर से बोलें।",
    micDenied: "माइक्रोफ़ोन की अनुमति नहीं मिली। कृपया अनुमति दें या संदेश टाइप करें।",
    voiceFailed: "आवाज़ पहचान विफल रही। आप अपना संदेश टाइप कर सकते हैं।",
    voiceUnsupported: "इस ब्राउज़र में वॉइस इनपुट समर्थित नहीं है; कृपया नीचे अपना प्रश्न लिखें।",
    voiceConsentTitle: "वॉइस इनपुट का उपयोग करें?",
    voiceConsentBody:
      "आपका ब्राउज़र ट्रांसक्रिप्ट बनाने के लिए माइक्रोफ़ोन ऑडियो प्रोसेस कर सकता है। Freeze Shield केवल ट्रांसक्रिप्ट सेव करता है, ऑडियो नहीं। आप चाहें तो टाइप भी कर सकते हैं।",
    notNow: "अभी नहीं",
    allowVoice: "इस सत्र के लिए अनुमति दें",
  },
  kn: {
    title: "Freeze Shield AI ಪ್ರಕರಣ ಅಧಿಕಾರಿ",
    subtitle:
      "ಲಭ್ಯವಿರುವ ಪ್ರಕರಣದ ದಾಖಲೆಗಳು ಮತ್ತು ಸಾಕ್ಷ್ಯಗಳ ಆಧಾರದ ಮೇಲೆ AI ಮಾರ್ಗದರ್ಶನ. ಇಂಗ್ಲಿಷ್, ಹಿಂದಿ ಮತ್ತು ಕನ್ನಡದಲ್ಲಿ ಲಭ್ಯವಿದೆ.",
    autoSpeakOn: "ಸ್ವಯಂ-ಧ್ವನಿ: ಆನ್",
    autoSpeakOff: "ಸ್ವಯಂ-ಧ್ವನಿ: ಆಫ್",
    listen: "ಕೇಳಿ",
    loading: "ಲೋಡ್ ಆಗುತ್ತಿದೆ...",
    pause: "ವಿರಾಮ",
    resume: "ಮುಂದುವರಿಸಿ",
    stop: "ನಿಲ್ಲಿಸಿ",
    send: "ಕಳುಹಿಸಿ",
    reviewing: "Freeze Shield AI ನಿಮ್ಮ ಪ್ರಕರಣದ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತಿದೆ...",
    quickActions: "ತ್ವರಿತ ಕ್ರಮಗಳು:",
    uploadNotice: "ಫ್ರೀಜ್ ನೋಟಿಸ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
    openEvidence: "ಸಾಕ್ಷ್ಯ ಸಂಗ್ರಹ ತೆರೆಯಿರಿ",
    generatePdf: "ಪ್ರಕರಣದ ಕಡತ PDF ರಚಿಸಿ",
    viewTransactions: "ಫ್ಲ್ಯಾಗ್ ಆದ ಪಾವತಿಗಳನ್ನು ನೋಡಿ",
    attachTitle: "ನೋಟಿಸ್ ಅಥವಾ ದಾಖಲೆ ಲಗತ್ತಿಸಿ",
    voiceTitle: "ಧ್ವನಿ ಇನ್‌ಪುಟ್",
    noSpeech: "ಯಾವುದೇ ಧ್ವನಿ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಮಾತನಾಡಿ.",
    micDenied: "ಮೈಕ್ರೋಫೋನ್ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ. ದಯವಿಟ್ಟು ಅನುಮತಿ ನೀಡಿ ಅಥವಾ ಟೈಪ್ ಮಾಡಿ.",
    voiceFailed: "ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ ವಿಫಲವಾಗಿದೆ. ನೀವು ಸಂದೇಶವನ್ನು ಟೈಪ್ ಮಾಡಬಹುದು.",
    voiceUnsupported: "ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಬೆಂಬಲಿತವಾಗಿಲ್ಲ; ದಯವಿಟ್ಟು ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.",
    voiceConsentTitle: "ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಬಳಸುವುದೇ?",
    voiceConsentBody:
      "ಪಠ್ಯ ರೂಪಾಂತರಕ್ಕಾಗಿ ನಿಮ್ಮ ಬ್ರೌಸರ್ ಮೈಕ್ರೋಫೋನ್ ಆಡಿಯೋವನ್ನು ಪ್ರಕ್ರಿಯೆಗೊಳಿಸಬಹುದು. Freeze Shield ಕೇವಲ ಪಠ್ಯವನ್ನು ಉಳಿಸುತ್ತದೆ, ಆಡಿಯೋ ಅಲ್ಲ. ನೀವು ಬದಲಿಗೆ ಟೈಪ್ ಕೂಡ ಮಾಡಬಹುದು.",
    notNow: "ಈಗ ಬೇಡ",
    allowVoice: "ಈ ಸೆಷನ್‌ಗೆ ಅನುಮತಿಸಿ",
  },
};

const SUGGESTED_BY_LANG: Record<LanguageCode, string[]> = {
  en: [
    "My bank account has been frozen. What should I do?",
    "Why was transaction PTM-UPI-20261215-8842 flagged?",
    "Which documents are still missing for my case?",
    "Can Freeze Shield unfreeze my bank account?",
  ],
  hi: [
    "मेरा बैंक खाता फ्रीज हो गया है। मुझे क्या करना चाहिए?",
    "मेरा लेनदेन क्यों फ्लैग किया गया?",
    "मेरे केस के लिए कौन से दस्तावेज़ बाकी हैं?",
  ],
  kn: [
    "ನನ್ನ ಬ್ಯಾಂಕ್ ಖಾತೆ ಫ್ರೀಜ್ ಆಗಿದೆ. ನಾನು ಏನು ಮಾಡಬೇಕು?",
    "ಈ ವಹಿವಾಟು ಏಕೆ ಫ್ಲ್ಯಾಗ್ ಆಗಿದೆ?",
    "ನನ್ನ ಪ್ರಕರಣಕ್ಕೆ ಯಾವ ದಾಖಲೆಗಳು ಬಾಕಿ ಇವೆ?",
  ],
};

function formatAssistantText(text: string) {
  return text
    .split(/\r?\n/)
    .map((line) => {
      const trimmed = line.trim();
      if (/^\|.*\|$/.test(trimmed)) {
        const cells = trimmed
          .slice(1, -1)
          .split("|")
          .map((cell) => cell.trim())
          .filter(Boolean);
        if (cells.every((cell) => /^:?-{3,}:?$/.test(cell))) return "";
        if (/currently on file|what is still needed/i.test(cells.join(" "))) return "Document status:";
        return cells.length ? `• ${cells.join(" — ")}` : "";
      }
      return line
        .replace(/^\s{0,3}#{1,6}\s*/, "")
        .replace(/^\s*(?:-{3,}|_{3,}|\*{3,})\s*$/, "")
        .replace(/^\s*[-*]\s+/, "• ")
        .replace(/\*\*(.*?)\*\*/g, "$1")
        .replace(/[*`]/g, "");
    })
    .filter((line) => line.length > 0)
    .join("\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function getInlineActions(
  text: string,
  lang: LanguageCode,
): Array<{ tab: string; label: string; icon: "notice" | "evidence" | "transactions" | "casefile" }> {
  const copy = ASSISTANT_COPY[lang];
  const lower = text.toLowerCase();
  const actions: Array<{ tab: string; label: string; icon: "notice" | "evidence" | "transactions" | "casefile" }> = [];

  const mentionsNotice =
    /notice|upload|scan|नोटिस|अपलोड|ನೋಟಿಸ್|ಅಪ್‌ಲೋಡ್/i.test(lower);
  const mentionsEvidence =
    /missing|document|invoice|bill|receipt|proof|evidence|checklist|दस्तावेज़|सबूत|रसीद|ದಾಖಲೆ|ಸಾಕ್ಷ್ಯ|ರಶೀದಿ/i.test(
      lower,
    );
  const mentionsTransaction =
    /transaction|flagged|payment|utr|ptm-upi|लेनदेन|लेन-देन|भुगतान|ವಹಿವಾಟು|ಪಾವತಿ/i.test(lower);
  const mentionsCaseFile =
    /case file|pdf|draft|summary|response|मसौदा|केस फ़ाइल|ಕರಡು|ಕಡತ/i.test(lower);

  if (mentionsEvidence) {
    actions.push({ tab: "evidence", label: copy.openEvidence, icon: "evidence" });
  }
  if (mentionsNotice) {
    actions.push({ tab: "notice", label: copy.uploadNotice, icon: "notice" });
  }
  if (mentionsTransaction) {
    actions.push({ tab: "transactions", label: copy.viewTransactions, icon: "transactions" });
  }
  if (mentionsCaseFile) {
    actions.push({ tab: "casefile", label: copy.generatePdf, icon: "casefile" });
  }
  return actions.slice(0, 3);
}

export function AssistantPage({
  language,
  onLanguageChange,
  onNavigate,
  onManageConsent,
}: {
  language: LanguageCode;
  onLanguageChange: (lang: LanguageCode) => void;
  onNavigate: (tab: string) => void;
  onManageConsent: () => void;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [cases, setCases] = useState<CaseSummaryItem[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<number | null>(null);
  const [casesLoaded, setCasesLoaded] = useState(false);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [listening, setListening] = useState(false);
  const [speechSupported, setSpeechSupported] = useState(true);
  const [voiceConsentGranted, setVoiceConsentGranted] = useState(false);
  const [showVoiceConsent, setShowVoiceConsent] = useState(false);
  const [error, setError] = useState("");
  const [aiPaused, setAiPaused] = useState(false);
  const [attachments, setAttachments] = useState<string[]>([]);
  const [speakingMessageId, setSpeakingMessageId] = useState<number | null>(null);
  const [isPaused, setIsPaused] = useState(false);
  const [loadingAudioId, setLoadingAudioId] = useState<number | null>(null);
  const [playbackRate, setPlaybackRate] = useState<number>(() => {
    const saved = Number(localStorage.getItem(VOICE_SPEED_KEY));
    return SPEED_OPTIONS.includes(saved as any) ? saved : 0.85;
  });
  const [autoSpeak, setAutoSpeak] = useState<boolean>(() => localStorage.getItem(AUTO_SPEAK_KEY) === "true");
  const copy = ASSISTANT_COPY[language];
  const fileInputRef = useRef<HTMLInputElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const voiceRecognitionRef = useRef<any>(null);
  const baseInputRef = useRef<string>("");
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const usingSpeechFallbackRef = useRef(false);

  useEffect(() => {
    let active = true;
    api.listCases().then((items: CaseSummaryItem[]) => {
      if (!active) return;
      setCases(items);
      const currentCase =
        items.find((item) => ["New", "Evidence Collection", "Awaiting Merchant Approval"].includes(item.status)) ??
        items.find((item) => item.status !== "Resolved") ??
        items[0];
      setSelectedCaseId(currentCase?.id ?? null);
      setCasesLoaded(true);
    }).catch((err: Error) => {
      if (!active) return;
      setError(err.message || "Could not load your cases.");
      setCasesLoaded(true);
    });
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) setSpeechSupported(false);
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!casesLoaded) return;
    api.getMessages(selectedCaseId ?? undefined)
      .then(setMessages)
      .catch((err: Error) => setError(err.message || "Could not load conversation history."));
  }, [casesLoaded, selectedCaseId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const stopPlayback = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
      audioRef.current = null;
    }
    if (audioUrlRef.current) {
      URL.revokeObjectURL(audioUrlRef.current);
      audioUrlRef.current = null;
    }
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    usingSpeechFallbackRef.current = false;
    setSpeakingMessageId(null);
    setIsPaused(false);
    setLoadingAudioId(null);
  };

  useEffect(() => {
    return () => {
      voiceRecognitionRef.current?.stop();
      stopPlayback();
    };
  }, []);

  const sendMessage = async (text?: string) => {
    const msgText = (text ?? input).trim();
    if (!msgText || sending) return;
    setSending(true);
    setError("");
    setAiPaused(false);
    try {
      const res = await api.sendChat({
        message: msgText,
        language,
        case_id: selectedCaseId ?? undefined,
        attachments,
      });
      setAttachments([]);
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      if (!text) setInput("");
      setError("");
      if (autoSpeak && res.assistant_message?.content) {
        void toggleListen(
          res.assistant_message.id,
          res.assistant_message.content,
          res.assistant_message.language || language,
        );
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "The AI Case Officer could not respond. Please try again.";
      if (/consent/i.test(message)) {
        setAiPaused(true);
        setError("");
      } else if (/failed to fetch|networkerror|load failed/i.test(message)) {
        setError(
          language === "hi"
            ? "AI सेवा से कनेक्शन नहीं हो पाया। कोई उत्तर तैयार या सेव नहीं हुआ। इंटरनेट जाँचें और फिर प्रयास करें।"
            : language === "kn"
              ? "AI ಸೇವೆಗೆ ಸಂಪರ್ಕ ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಯಾವುದೇ ಉತ್ತರವನ್ನು ರಚಿಸಿಲ್ಲ ಅಥವಾ ಉಳಿಸಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
              : "Could not connect to the AI service. No answer was generated or saved. Check your connection and try again.",
        );
      } else {
        setError(message);
      }
    } finally {
      setSending(false);
    }
  };

  const startVoiceInput = () => {
    if (listening) {
      voiceRecognitionRef.current?.stop();
      return;
    }
    const SpeechRec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRec) {
      setSpeechSupported(false);
      return;
    }
    stopPlayback();
    baseInputRef.current = input.trim();
    const rec = new SpeechRec();
    voiceRecognitionRef.current = rec;
    rec.lang = language === "hi" ? "hi-IN" : language === "kn" ? "kn-IN" : "en-IN";
    rec.continuous = false;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    rec.onstart = () => {
      setError("");
      setListening(true);
    };
    rec.onend = () => {
      setListening(false);
      voiceRecognitionRef.current = null;
    };
    rec.onerror = (event: any) => {
      setListening(false);
      voiceRecognitionRef.current = null;
      if (event?.error === "aborted") return;
      if (event?.error === "no-speech") {
        setError(copy.noSpeech);
        return;
      }
      if (event?.error === "not-allowed" || event?.error === "service-not-allowed") {
        setError(copy.micDenied);
        return;
      }
      setError(copy.voiceFailed);
    };
    rec.onresult = (event: any) => {
      const parts: string[] = [];
      for (let i = 0; i < event.results.length; i++) {
        const piece = event.results[i]?.[0]?.transcript?.trim();
        if (!piece) continue;
        // Guard against browsers that emit duplicate consecutive result segments
        if (parts.length === 0 || parts[parts.length - 1] !== piece) {
          parts.push(piece);
        }
      }
      const sessionTranscript = parts.join(" ").trim();
      if (!sessionTranscript) return;
      setInput(baseInputRef.current ? `${baseInputRef.current} ${sessionTranscript}` : sessionTranscript);
    };
    try {
      rec.start();
    } catch {
      setListening(false);
      voiceRecognitionRef.current = null;
      setError("Could not start voice recognition. You can type your message instead.");
    }
  };

  const handleVoiceInput = () => {
    if (listening) {
      voiceRecognitionRef.current?.stop();
      return;
    }
    if (!voiceConsentGranted) {
      setShowVoiceConsent(true);
      return;
    }
    startVoiceInput();
  };

  const playWithSpeechSynthesisFallback = (messageId: number, cleanText: string, lang: LanguageCode) => {
    if (!("speechSynthesis" in window)) {
      setError("Text-to-speech is not supported in this browser.");
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(cleanText);
    utter.rate = playbackRate;
    const targetLang = lang === "hi" ? "hi-IN" : lang === "kn" ? "kn-IN" : "en-IN";
    utter.lang = targetLang;
    const voices = window.speechSynthesis.getVoices();
    const langPrefix = targetLang.split("-")[0];
    const matchedVoice =
      voices.find((v) => v.lang.toLowerCase() === targetLang.toLowerCase()) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(langPrefix));
    if (matchedVoice) utter.voice = matchedVoice;

    usingSpeechFallbackRef.current = true;
    setSpeakingMessageId(messageId);
    setIsPaused(false);
    utter.onend = () => {
      usingSpeechFallbackRef.current = false;
      setSpeakingMessageId(null);
      setIsPaused(false);
    };
    utter.onerror = () => {
      usingSpeechFallbackRef.current = false;
      setSpeakingMessageId(null);
      setIsPaused(false);
    };
    window.speechSynthesis.speak(utter);
  };

  const toggleListen = async (messageId: number, text: string, lang: LanguageCode) => {
    if (speakingMessageId === messageId) {
      if (audioRef.current) {
        if (isPaused) {
          try {
            await audioRef.current.play();
            setIsPaused(false);
          } catch {
            stopPlayback();
          }
        } else {
          audioRef.current.pause();
          setIsPaused(true);
        }
        return;
      }
      if (usingSpeechFallbackRef.current && "speechSynthesis" in window) {
        if (isPaused) {
          window.speechSynthesis.resume();
          setIsPaused(false);
        } else {
          window.speechSynthesis.pause();
          setIsPaused(true);
        }
        return;
      }
    }

    stopPlayback();
    const cleanText = formatAssistantText(text);
    if (!cleanText) return;

    setLoadingAudioId(messageId);
    try {
      const blob = await api.synthesizeSpeech(cleanText, lang);
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audio.playbackRate = playbackRate;
      audioRef.current = audio;
      audioUrlRef.current = url;
      usingSpeechFallbackRef.current = false;

      audio.onended = () => {
        stopPlayback();
      };
      audio.onerror = () => {
        stopPlayback();
        playWithSpeechSynthesisFallback(messageId, cleanText, lang);
      };

      setLoadingAudioId(null);
      setSpeakingMessageId(messageId);
      setIsPaused(false);
      await audio.play();
    } catch {
      setLoadingAudioId(null);
      playWithSpeechSynthesisFallback(messageId, cleanText, lang);
    }
  };

  const handlePlaybackRateChange = (rate: number) => {
    setPlaybackRate(rate);
    localStorage.setItem(VOICE_SPEED_KEY, String(rate));
    if (audioRef.current) {
      audioRef.current.playbackRate = rate;
    }
  };

  const toggleAutoSpeak = () => {
    setAutoSpeak((prev) => {
      const next = !prev;
      localStorage.setItem(AUTO_SPEAK_KEY, String(next));
      return next;
    });
  };

  const handleFileAttach = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("doc_type", "freeze_notice");
    if (selectedCaseId !== null) fd.append("case_id", String(selectedCaseId));
    try {
      const uploaded = await api.uploadDocument(fd);
      setAttachments((prev) => [...prev, uploaded.original_filename]);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "The document could not be uploaded.");
    } finally {
      e.target.value = "";
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">{copy.title}</h2>
          <p className="text-xs text-slate-500">{copy.subtitle}</p>
        </div>
        <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto">
          <button
            type="button"
            onClick={toggleAutoSpeak}
            aria-pressed={autoSpeak}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium cursor-pointer transition-colors ${
              autoSpeak
                ? "border-[#0F294A] bg-[#0F294A]/10 text-[#0F294A]"
                : "border-slate-300 bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            <Volume2 className="h-3.5 w-3.5" />
            {autoSpeak ? copy.autoSpeakOn : copy.autoSpeakOff}
          </button>
          {cases.length > 0 && (
            <select
              aria-label="Case context"
              value={selectedCaseId ?? ""}
              onChange={(e) => setSelectedCaseId(Number(e.target.value))}
              className="w-full min-w-0 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800 sm:w-auto sm:max-w-[210px]"
            >
              {cases.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.case_ref} · {item.status}
                </option>
              ))}
            </select>
          )}
          <Languages className="h-4 w-4 text-slate-500" />
          <select
            value={language}
            onChange={(e) => onLanguageChange(e.target.value as LanguageCode)}
            className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 sm:flex-none"
          >
            <option value="en">English</option>
            <option value="hi">हिन्दी (Hindi)</option>
            <option value="kn">ಕನ್ನಡ (Kannada)</option>
          </select>
        </div>
      </div>

      <Card className="flex flex-col h-[68vh] min-h-[460px] overflow-hidden">
        {aiPaused && (
          <div role="status" className="flex flex-wrap items-center justify-between gap-2 border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900">
            <span>AI paused because your data-processing consent is off. No AI response was generated.</span>
            <button type="button" onClick={onManageConsent} className="font-semibold underline">Manage consent</button>
          </div>
        )}
        {error && <div role="alert" className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900">{error}</div>}
        {/* Chat Messages */}
        <div className="min-w-0 flex-1 space-y-4 overflow-y-auto bg-slate-50/50 p-3 sm:p-5">
          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex min-w-0 gap-2 sm:gap-3 ${m.sender === "user" ? "justify-end" : "justify-start"}`}
            >
              {m.sender === "assistant" && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#0F294A] text-white">
                  <Bot className="h-4 w-4" />
                </div>
              )}
              <div
                className={`min-w-0 max-w-[calc(100%_-_2.5rem)] break-words rounded-xl px-3 py-3 text-sm leading-relaxed shadow-xs [overflow-wrap:anywhere] sm:max-w-[78%] sm:px-4 ${
                  m.sender === "user"
                    ? "bg-[#0F294A] text-white"
                    : "border border-slate-200 bg-white text-slate-800"
                }`}
              >
                <div className="whitespace-pre-wrap break-words [overflow-wrap:anywhere]">{m.sender === "assistant" ? formatAssistantText(m.content) : m.content}</div>
                {m.sender === "assistant" && (() => {
                  const inlineActions = getInlineActions(m.content, m.language || language);
                  if (inlineActions.length === 0) return null;
                  return (
                    <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-slate-100 pt-2">
                      {inlineActions.map((act) => (
                        <button
                          key={act.tab}
                          type="button"
                          onClick={() => onNavigate(act.tab)}
                          className="inline-flex items-center gap-1 rounded-md border border-[#0F294A]/20 bg-[#0F294A]/5 px-2.5 py-1 text-[11px] font-medium text-[#0F294A] hover:bg-[#0F294A]/10 cursor-pointer"
                        >
                          {act.icon === "notice" && <FileSearch className="h-3 w-3" />}
                          {act.icon === "evidence" && <FolderCheck className="h-3 w-3" />}
                          {act.icon === "transactions" && <Receipt className="h-3 w-3" />}
                          {act.icon === "casefile" && <FileText className="h-3 w-3" />}
                          <span>{act.label}</span>
                          <ArrowRight className="h-3 w-3" />
                        </button>
                      ))}
                    </div>
                  );
                })()}
                {m.attachments && m.attachments.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {m.attachments.map((a, i) => (
                      <span key={i} className="max-w-full break-all rounded bg-white/15 px-2 py-0.5 text-[11px]">
                        📎 {a}
                      </span>
                    ))}
                  </div>
                )}
                <div
                  className={`mt-2 flex items-center justify-between gap-3 text-[10px] ${
                    m.sender === "user" ? "text-slate-300" : "text-slate-400"
                  }`}
                >
                  <span>{formatDateTime(m.created_at)}</span>
                  <div className="flex items-center gap-2">
                    {m.sender === "assistant" && (
                      <>
                        <button
                          type="button"
                          disabled={loadingAudioId === m.id}
                          onClick={() => toggleListen(m.id, m.content, m.language)}
                          title={
                            speakingMessageId === m.id
                              ? isPaused
                                ? "Resume audio"
                                : "Pause audio"
                              : "Listen (Text-to-Speech)"
                          }
                          className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 cursor-pointer disabled:opacity-50 ${
                            speakingMessageId === m.id
                              ? "bg-[#0F294A]/10 text-[#0F294A] font-medium"
                              : "text-slate-500 hover:bg-slate-100 hover:text-[#0F294A]"
                          }`}
                        >
                          {loadingAudioId === m.id ? (
                            <>
                              <Volume2 className="h-3 w-3 animate-pulse" />
                              {copy.loading}
                            </>
                          ) : speakingMessageId === m.id ? (
                            isPaused ? (
                              <>
                                <Play className="h-3 w-3" />
                                {copy.resume}
                              </>
                            ) : (
                              <>
                                <Pause className="h-3 w-3" />
                                {copy.pause}
                              </>
                            )
                          ) : (
                            <>
                              <Volume2 className="h-3 w-3" />
                              {copy.listen}
                            </>
                          )}
                        </button>
                        {speakingMessageId === m.id && (
                          <button
                            type="button"
                            onClick={stopPlayback}
                            title={copy.stop}
                            className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-slate-500 hover:bg-red-50 hover:text-red-600 cursor-pointer"
                          >
                            <Square className="h-2.5 w-2.5 fill-current" />
                            {copy.stop}
                          </button>
                        )}
                        <select
                          value={playbackRate}
                          onChange={(e) => handlePlaybackRateChange(Number(e.target.value))}
                          aria-label="Voice playback speed"
                          title="Voice speed (0.75x slower to 1.5x faster)"
                          className="rounded border border-slate-200 bg-slate-50 px-1 py-0.5 text-[10px] text-slate-600 hover:border-slate-300 focus:border-[#0F294A] focus:outline-none cursor-pointer"
                        >
                          {SPEED_OPTIONS.map((rate) => (
                            <option key={rate} value={rate}>
                              {rate === 1 ? "1.0x" : `${rate}x`}
                            </option>
                          ))}
                        </select>
                      </>
                    )}
                  </div>
                </div>
              </div>
              {m.sender === "user" && (
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700">
                  <UserIcon className="h-4 w-4" />
                </div>
              )}
            </div>
          ))}

          {sending && (
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <div className="h-2 w-2 animate-bounce rounded-full bg-[#0F294A]" />
              <span>{copy.reviewing}</span>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Suggested Questions */}
        <div className="border-t border-slate-200 bg-white px-4 py-2.5 flex flex-wrap gap-2">
          {SUGGESTED_BY_LANG[language].map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => sendMessage(q)}
              className="max-w-full break-words rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-left text-xs text-slate-700 hover:bg-slate-100 cursor-pointer"
            >
              {q}
            </button>
          ))}
        </div>

        {/* Input Bar */}
        <div className="border-t border-slate-200 bg-white p-3">
          {!speechSupported && (
            <p className="mb-1.5 text-[11px] text-amber-700">
              {copy.voiceUnsupported}
            </p>
          )}
          {attachments.length > 0 && (
            <div className="mb-2 flex flex-wrap gap-1.5">
              {attachments.map((a, i) => (
                <span key={i} className="max-w-full break-all rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
                  📎 {a}
                </span>
              ))}
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="grid min-w-0 grid-cols-[auto_auto_minmax(0,1fr)] items-center gap-2 sm:flex"
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.txt"
              onChange={handleFileAttach}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              title={copy.attachTitle}
              className="rounded-lg border border-slate-300 p-2 text-slate-600 hover:bg-slate-50 cursor-pointer"
            >
              <Paperclip className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={handleVoiceInput}
              disabled={!speechSupported}
              title={copy.voiceTitle}
              className={`rounded-lg border p-2 cursor-pointer ${
                listening
                  ? "border-red-300 bg-red-50 text-red-600"
                  : "border-slate-300 text-slate-600 hover:bg-slate-50 disabled:opacity-40"
              }`}
            >
              {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                language === "hi"
                  ? "अपना सवाल लिखें या माइक का उपयोग करें..."
                  : language === "kn"
                  ? "ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮೈಕ್ ಬಳಸಿ..."
                  : "Ask about your freeze notice, flagged payment, or missing documents..."
              }
              className="min-w-0 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="col-span-3 inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-[#0F294A] px-4 py-2 text-sm font-medium text-white hover:bg-[#173a66] disabled:opacity-50 cursor-pointer sm:col-span-1 sm:w-auto"
            >
              <Send className="h-4 w-4" />
              {copy.send}
            </button>
          </form>
        </div>
      </Card>

      {showVoiceConsent && (
        <div className="fixed inset-0 z-[90] flex items-center justify-center bg-slate-950/50 p-4">
          <div role="dialog" aria-modal="true" aria-labelledby="voice-consent-title" className="w-full max-w-md rounded-2xl bg-white p-5 shadow-xl">
            <h3 id="voice-consent-title" className="text-base font-bold text-slate-900">{copy.voiceConsentTitle}</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              {copy.voiceConsentBody}
            </p>
            {error && <p role="alert" className="mt-2 text-xs font-medium text-red-700">{error}</p>}
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowVoiceConsent(false)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700"
              >
                {copy.notNow}
              </button>
              <button
                type="button"
                onClick={async () => {
                  try {
                    await api.recordVoiceConsent();
                    setVoiceConsentGranted(true);
                    setShowVoiceConsent(false);
                    startVoiceInput();
                    setError("");
                  } catch (err) {
                    setError(err instanceof Error ? err.message : "Could not record voice consent.");
                  }
                }}
                className="rounded-lg bg-[#0F294A] px-3 py-2 text-xs font-semibold text-white"
              >
                {copy.allowVoice}
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="flex flex-wrap gap-2 text-xs text-slate-500">
        <span>{copy.quickActions}</span>
        <button onClick={() => onNavigate("notice")} className="text-[#0F294A] font-medium hover:underline cursor-pointer">
          {copy.uploadNotice} →
        </button>
        <button onClick={() => onNavigate("evidence")} className="text-[#0F294A] font-medium hover:underline cursor-pointer">
          {copy.openEvidence} →
        </button>
        <button onClick={() => onNavigate("casefile")} className="text-[#0F294A] font-medium hover:underline cursor-pointer">
          {copy.generatePdf} →
        </button>
      </div>
    </div>
  );
}
