import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileText,
  Pause,
  Play,
  Save,
  Square,
  Upload,
  Volume2,
} from "lucide-react";

const VOICE_SPEED_KEY = "freeze_shield_voice_speed";
const SPEED_OPTIONS = [0.75, 0.85, 1, 1.25, 1.5] as const;

const AUDIO_LABELS: Record<
  LanguageCode,
  { listen: string; loading: string; pause: string; resume: string; stop: string }
> = {
  en: { listen: "Listen", loading: "Loading...", pause: "Pause", resume: "Resume", stop: "Stop" },
  hi: { listen: "सुनें", loading: "लोड हो रहा है...", pause: "रोकें", resume: "जारी रखें", stop: "बंद करें" },
  kn: { listen: "ಕೇಳಿ", loading: "ಲೋಡ್ ಆಗುತ್ತಿದೆ...", pause: "ವಿರಾಮ", resume: "ಮುಂದುವರಿಸಿ", stop: "ನಿಲ್ಲಿಸಿ" },
};
import { api } from "../lib/api";
import { DocumentItem, LanguageCode } from "../types";
import { Card, LoadingState, formatDateTime } from "../components/ui";

const NOTICE_COPY: Record<
  LanguageCode,
  {
    title: string;
    subtitle: string;
    sampleNotices: string;
    uploadHeading: string;
    uploadSub: string;
    uploading: string;
    chooseFile: string;
    pasteHeading: string;
    pastePlaceholder: string;
    extractBtn: string;
    loading: string;
    uploadedList: string;
    limitedInfo: string;
    limitedDesc: string;
    localOnlyNotice: string;
    origHeading: string;
    noSummary: string;
    simpleHeading: string;
    noExplanation: string;
    nextHeading: string;
    fieldsHeading: string;
    fieldsSub: string;
    saving: string;
    saveEdits: string;
    savedMsg: string;
    notFound: string;
    rawOcr: string;
    noRawText: string;
  }
> = {
  en: {
    title: "Freeze Notice Analyser (OCR + AI)",
    subtitle: "Upload a bank freeze/lien notice (PDF, PNG/JPG) or paste a bank SMS. Extracts facts without fabricating missing fields.",
    sampleNotices: "Sample demo notices:",
    uploadHeading: "1. Upload Notice PDF or Photo",
    uploadSub: "Uses PyMuPDF for PDFs and RapidOCR for scanned images (max 10 MB).",
    uploading: "Running OCR & AI analysis...",
    chooseFile: "Click to choose PDF, PNG, JPG, or TXT",
    pasteHeading: "2. Or Paste Bank SMS / Email Notice",
    pastePlaceholder: "Paste bank hold/lien message here (e.g., Bank Name: Canara Bank, Notice Ref: ..., Hold Amount: Rs. 5,000...)",
    extractBtn: "Extract & Explain Text",
    loading: "Loading analysed notices...",
    uploadedList: "Uploaded Notices",
    limitedInfo: "Limited Information Detected:",
    limitedDesc: "This document does not contain enough readable fields. Please upload a clearer photo/PDF or fill in missing details below.",
    localOnlyNotice: "AI is unavailable. This explanation was generated locally from extracted notice fields only; verify the fields against the original notice.",
    origHeading: "Original Notice Information",
    noSummary: "No summary available.",
    simpleHeading: "Simple Explanation (For Merchant)",
    noExplanation: "No explanation available.",
    nextHeading: "What should I do next?",
    fieldsHeading: "Extracted Notice Fields",
    fieldsSub: "Missing fields are left blank—never fabricated. Edit any incorrect field below.",
    saving: "Saving...",
    saveEdits: "Save Edits",
    savedMsg: "Edits saved. They will remain attached to this notice.",
    notFound: "Not found in document",
    rawOcr: "View Raw OCR Extracted Text",
    noRawText: "No text extracted.",
  },
  hi: {
    title: "फ़्रीज़ नोटिस विश्लेषक (OCR + AI)",
    subtitle: "बैंक फ़्रीज़/लियन नोटिस (PDF, PNG/JPG) अपलोड करें या बैंक SMS पेस्ट करें। बिना कुछ मनगढ़ंत जोड़े तथ्य निकालता है।",
    sampleNotices: "डेमो नोटिस नमूने:",
    uploadHeading: "1. नोटिस PDF या फ़ोटो अपलोड करें",
    uploadSub: "PDF के लिए PyMuPDF और स्कैन की गई इमेज के लिए RapidOCR का उपयोग करता है (अधिकतम 10 MB)।",
    uploading: "OCR और AI विश्लेषण चल रहा है...",
    chooseFile: "PDF, PNG, JPG या TXT चुनने के लिए क्लिक करें",
    pasteHeading: "2. या बैंक SMS / ईमेल नोटिस पेस्ट करें",
    pastePlaceholder: "यहाँ बैंक होल्ड/लियन संदेश पेस्ट करें (जैसे, Bank Name: Canara Bank, Notice Ref: ..., Hold Amount: Rs. 5,000...)",
    extractBtn: "टेक्स्ट निकालें और समझाएँ",
    loading: "विश्लेषित नोटिस लोड हो रहे हैं...",
    uploadedList: "अपलोड किए गए नोटिस",
    limitedInfo: "सीमित जानकारी मिली:",
    limitedDesc: "इस दस्तावेज़ में पर्याप्त पठनीय फ़ील्ड नहीं मिले। कृपया साफ़ फ़ोटो/PDF अपलोड करें या नीचे विवरण भरें।",
    localOnlyNotice: "AI उपलब्ध नहीं है। यह व्याख्या केवल निकाले गए नोटिस फ़ील्ड से स्थानीय रूप से तैयार की गई है; मूल नोटिस से मिलान करें।",
    origHeading: "मूल नोटिस जानकारी",
    noSummary: "कोई सारांश उपलब्ध नहीं है।",
    simpleHeading: "सरल व्याख्या (व्यापारी के लिए)",
    noExplanation: "कोई व्याख्या उपलब्ध नहीं है।",
    nextHeading: "मुझे आगे क्या करना चाहिए?",
    fieldsHeading: "निकाले गए नोटिस फ़ील्ड",
    fieldsSub: "जो फ़ील्ड नहीं मिले उन्हें खाली छोड़ा गया है। नीचे किसी भी गलत फ़ील्ड को सुधारें।",
    saving: "सेव हो रहा है...",
    saveEdits: "बदलाव सेव करें",
    savedMsg: "बदलाव सेव हो गए और इस नोटिस से जुड़े रहेंगे।",
    notFound: "दस्तावेज़ में नहीं मिला",
    rawOcr: "निकाला गया कच्चा OCR टेक्स्ट देखें",
    noRawText: "कोई टेक्स्ट नहीं मिला।",
  },
  kn: {
    title: "ಫ್ರೀಜ್ ನೋಟಿಸ್ ವಿಶ್ಲೇಷಕ (OCR + AI)",
    subtitle: "ಬ್ಯಾಂಕ್ ಫ್ರೀಜ್/ಲಿಯನ್ ನೋಟಿಸ್ (PDF, PNG/JPG) ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅಥವಾ ಬ್ಯಾಂಕ್ SMS ಪೇಸ್ಟ್ ಮಾಡಿ.",
    sampleNotices: "ಡೆಮೊ ನೋಟಿಸ್ ಮಾದರಿಗಳು:",
    uploadHeading: "1. ನೋಟಿಸ್ PDF ಅಥವಾ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ",
    uploadSub: "PDF ಗಳಿಗೆ PyMuPDF ಮತ್ತು ಸ್ಕ್ಯಾನ್ ಚಿತ್ರಗಳಿಗೆ RapidOCR ಬಳಸುತ್ತದೆ (ಗರಿಷ್ಠ 10 MB).",
    uploading: "OCR ಮತ್ತು AI ವಿಶ್ಲೇಷಣೆ ನಡೆಯುತ್ತಿದೆ...",
    chooseFile: "PDF, PNG, JPG, ಅಥವಾ TXT ಆಯ್ಕೆ ಮಾಡಲು ಕ್ಲಿಕ್ ಮಾಡಿ",
    pasteHeading: "2. ಅಥವಾ ಬ್ಯಾಂಕ್ SMS / ಇಮೇಲ್ ನೋಟಿಸ್ ಪೇಸ್ಟ್ ಮಾಡಿ",
    pastePlaceholder: "ಬ್ಯಾಂಕ್ ಹೋಲ್ಡ್/ಲಿಯನ್ ಸಂದೇಶವನ್ನು ಇಲ್ಲಿ ಪೇಸ್ಟ್ ಮಾಡಿ...",
    extractBtn: "ಪಠ್ಯವನ್ನು ತೆಗೆದು ವಿವರಿಸಿ",
    loading: "ವಿಶ್ಲೇಷಿಸಿದ ನೋಟಿಸ್‌ಗಳನ್ನು ಲೋಡ್ ಮಾಡಲಾಗುತ್ತಿದೆ...",
    uploadedList: "ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ನೋಟಿಸ್‌ಗಳು",
    limitedInfo: "ಸೀಮಿತ ಮಾಹಿತಿ ಕಂಡುಬಂದಿದೆ:",
    limitedDesc: "ಈ ದಾಖಲೆಯಲ್ಲಿ ಸಾಕಷ್ಟು ಓದಬಲ್ಲ ಕ್ಷೇತ್ರಗಳಿಲ್ಲ. ದಯವಿಟ್ಟು ಸ್ಪಷ್ಟವಾದ ಫೋಟೋ/PDF ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅಥವಾ ಕೆಳಗೆ ವಿವರಗಳನ್ನು ಭರ್ತಿ ಮಾಡಿ.",
    localOnlyNotice: "AI ಲಭ್ಯವಿಲ್ಲ. ಈ ವಿವರಣೆಯನ್ನು ತೆಗೆದ ನೋಟಿಸ್ ಕ್ಷೇತ್ರಗಳಿಂದ ಮಾತ್ರ ಸ್ಥಳೀಯವಾಗಿ ರಚಿಸಲಾಗಿದೆ.",
    origHeading: "ಮೂಲ ನೋಟಿಸ್ ಮಾಹಿತಿ",
    noSummary: "ಯಾವುದೇ ಸಾರಾಂಶ ಲಭ್ಯವಿಲ್ಲ.",
    simpleHeading: "ಸರಳ ವಿವರಣೆ (ವ್ಯಾಪಾರಿಗಾಗಿ)",
    noExplanation: "ಯಾವುದೇ ವಿವರಣೆ ಲಭ್ಯವಿಲ್ಲ.",
    nextHeading: "ಮುಂದೆ ನಾನು ಏನು ಮಾಡಬೇಕು?",
    fieldsHeading: "ತೆಗೆದ ನೋಟಿಸ್ ಕ್ಷೇತ್ರಗಳು",
    fieldsSub: "ಕಾಣದ ಕ್ಷೇತ್ರಗಳನ್ನು ಖಾಲಿ ಬಿಡಲಾಗಿದೆ. ತಪ್ಪಿದ್ದರೆ ಕೆಳಗೆ ತಿದ್ದುಪಡಿ ಮಾಡಿ.",
    saving: "ಉಳಿಸಲಾಗುತ್ತಿದೆ...",
    saveEdits: "ತಿದ್ದುಪಡಿಗಳನ್ನು ಉಳಿಸಿ",
    savedMsg: "ತಿದ್ದುಪಡಿಗಳನ್ನು ಉಳಿಸಲಾಗಿದೆ.",
    notFound: "ದಾಖಲೆಯಲ್ಲಿ ಕಂಡುಬಂದಿಲ್ಲ",
    rawOcr: "ಕಚ್ಚಾ OCR ಪಠ್ಯವನ್ನು ನೋಡಿ",
    noRawText: "ಯಾವುದೇ ಪಠ್ಯ ಕಂಡುಬಂದಿಲ್ಲ.",
  },
};

const FIELD_LABELS: Record<LanguageCode, Record<string, string>> = {
  en: {
    bank_name: "Bank Name",
    notice_ref: "Notice / Reference No.",
    account_identifier: "Account Identifier (Masked)",
    notice_date: "Date of Notice",
    amount_involved: "Amount Involved",
    transaction_ref: "Transaction Reference",
    authority: "Investigating Authority",
    reason: "Stated Reason / Grounds",
    required_documents: "Required Documents",
    contact_instructions: "Contact / Response Instructions",
  },
  hi: {
    bank_name: "बैंक का नाम",
    notice_ref: "नोटिस / संदर्भ संख्या",
    account_identifier: "खाता संख्या (मास्क की गई)",
    notice_date: "नोटिस की तारीख",
    amount_involved: "रोकी गई राशि",
    transaction_ref: "लेन-देन संदर्भ",
    authority: "जाँच एजेंसी / प्राधिकरण",
    reason: "बताया गया कारण",
    required_documents: "आवश्यक दस्तावेज़",
    contact_instructions: "संपर्क / जवाब निर्देश",
  },
  kn: {
    bank_name: "ಬ್ಯಾಂಕ್ ಹೆಸರು",
    notice_ref: "ನೋಟಿಸ್ / ಉಲ್ಲೇಖ ಸಂಖ್ಯೆ",
    account_identifier: "ಖಾತೆ ಸಂಖ್ಯೆ (ಮಾಸ್ಕ್ ಮಾಡಲಾಗಿದೆ)",
    notice_date: "ನೋಟಿಸ್ ದಿನಾಂಕ",
    amount_involved: "ತಡೆಹಿಡಿದ ಮೊತ್ತ",
    transaction_ref: "ವಹಿವಾಟು ಉಲ್ಲೇಖ",
    authority: "ತನಿಖಾ ಪ್ರಾಧಿಕಾರ",
    reason: "ತಿಳಿಸಿದ ಕಾರಣ",
    required_documents: "ಅಗತ್ಯವಿರುವ ದಾಖಲೆಗಳು",
    contact_instructions: "ಸಂಪರ್ಕ / ಉತ್ತರ ಸೂಚನೆಗಳು",
  },
};

export function NoticeAnalyserPage({
  refreshKey,
  language = "en",
}: {
  refreshKey: number;
  language?: LanguageCode;
}) {
  const copy = NOTICE_COPY[language];
  const fieldLabels = FIELD_LABELS[language];
  const [notices, setNotices] = useState<DocumentItem[]>([]);
  const [selected, setSelected] = useState<DocumentItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [rawText, setRawText] = useState("");
  const [error, setError] = useState("");
  const [fieldSaveMessage, setFieldSaveMessage] = useState("");
  const [editedValues, setEditedValues] = useState<Record<string, string>>({});
  const [savingFields, setSavingFields] = useState(false);
  const [samples, setSamples] = useState<{ filename: string; size_bytes: number }[]>([]);
  const [translatedMap, setTranslatedMap] = useState<Record<string, string>>({});
  const [translating, setTranslating] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [loadingAudio, setLoadingAudio] = useState(false);
  const [playbackRate, setPlaybackRate] = useState<number>(() => {
    const saved = Number(localStorage.getItem(VOICE_SPEED_KEY));
    return SPEED_OPTIONS.includes(saved as any) ? saved : 0.85;
  });
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUrlRef = useRef<string | null>(null);
  const usingFallbackRef = useRef(false);
  const audioCopy = AUDIO_LABELS[language];

  const stopAudio = () => {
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
    usingFallbackRef.current = false;
    setIsSpeaking(false);
    setIsPaused(false);
    setLoadingAudio(false);
  };

  useEffect(() => () => stopAudio(), []);

  useEffect(() => {
    stopAudio();
    if (!selected?.ai_explanation || language === "en") return;
    const key = `${selected.id}:${language}`;
    if (translatedMap[key]) return;
    let active = true;
    setTranslating(true);
    api
      .translateText(selected.ai_explanation, language)
      .then((res) => {
        if (!active) return;
        setTranslatedMap((prev) => ({ ...prev, [key]: res.translated_text }));
      })
      .catch(() => {
        // Keep original text on failure
      })
      .finally(() => {
        if (active) setTranslating(false);
      });
    return () => {
      active = false;
    };
  }, [selected?.id, selected?.ai_explanation, language]);

  const displayedExplanation =
    selected?.ai_explanation
      ? language === "en"
        ? selected.ai_explanation
        : translatedMap[`${selected.id}:${language}`] || selected.ai_explanation
      : "";

  const speakFallback = (text: string) => {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = playbackRate;
    const targetLang = language === "hi" ? "hi-IN" : language === "kn" ? "kn-IN" : "en-IN";
    utter.lang = targetLang;
    const voices = window.speechSynthesis.getVoices();
    const prefix = targetLang.split("-")[0];
    const matched =
      voices.find((v) => v.lang.toLowerCase() === targetLang.toLowerCase()) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(prefix));
    if (matched) utter.voice = matched;
    usingFallbackRef.current = true;
    setIsSpeaking(true);
    setIsPaused(false);
    utter.onend = () => stopAudio();
    utter.onerror = () => stopAudio();
    window.speechSynthesis.speak(utter);
  };

  const toggleListenExplanation = async () => {
    if (isSpeaking) {
      if (audioRef.current) {
        if (isPaused) {
          await audioRef.current.play().catch(() => stopAudio());
          setIsPaused(false);
        } else {
          audioRef.current.pause();
          setIsPaused(true);
        }
        return;
      }
      if (usingFallbackRef.current && "speechSynthesis" in window) {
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
    if (!displayedExplanation) return;
    stopAudio();
    setLoadingAudio(true);
    try {
      let textToSpeak = displayedExplanation;
      if (language !== "en" && !translatedMap[`${selected?.id}:${language}`]) {
        const res = await api.translateText(displayedExplanation, language);
        textToSpeak = res.translated_text;
        if (selected?.id) {
          setTranslatedMap((prev) => ({ ...prev, [`${selected.id}:${language}`]: textToSpeak }));
        }
      }
      const blob = await api.synthesizeSpeech(textToSpeak, language);
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audio.playbackRate = playbackRate;
      audioRef.current = audio;
      audioUrlRef.current = url;
      usingFallbackRef.current = false;
      audio.onended = () => stopAudio();
      audio.onerror = () => {
        stopAudio();
        speakFallback(textToSpeak);
      };
      setLoadingAudio(false);
      setIsSpeaking(true);
      setIsPaused(false);
      await audio.play();
    } catch {
      setLoadingAudio(false);
      speakFallback(displayedExplanation);
    }
  };

  const handleRateChange = (rate: number) => {
    setPlaybackRate(rate);
    localStorage.setItem(VOICE_SPEED_KEY, String(rate));
    if (audioRef.current) audioRef.current.playbackRate = rate;
  };

  const load = () => {
    setLoading(true);
    Promise.all([api.listDocuments("freeze_notice"), api.listSampleDocs()])
      .then(([docs, smps]) => {
        setNotices(docs);
        setSamples(smps);
        if (docs.length > 0 && !selected) {
          selectDoc(docs[0]);
        }
      })
      .catch((err: Error) => {
        setError(err.message || "Notices could not be loaded. Please retry.");
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [refreshKey]);

  const selectDoc = (doc: DocumentItem) => {
    setSelected(doc);
    const map: Record<string, string> = {};
    doc.extracted_fields.forEach((f) => {
      map[f.field_name] = f.field_value || "";
    });
    setEditedValues(map);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("doc_type", "freeze_notice");
      const doc = await api.uploadDocument(fd);
      setNotices((prev) => [doc, ...prev]);
      selectDoc(doc);
    } catch (err: any) {
      setError(err.message || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleTextAnalyse = async () => {
    if (!rawText.trim()) return;
    setError("");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("raw_text", rawText);
      fd.append("doc_type", "freeze_notice");
      const doc = await api.uploadDocument(fd);
      setRawText("");
      setNotices((prev) => [doc, ...prev]);
      selectDoc(doc);
    } catch (err: any) {
      setError(err.message || "Analysis failed");
    } finally {
      setUploading(false);
    }
  };

  const saveFieldEdits = async () => {
    if (!selected) return;
    setSavingFields(true);
    setError("");
    setFieldSaveMessage("");
    try {
      const payload = Object.entries(editedValues).map(([field_name, field_value]) => ({
        field_name,
        field_value: field_value.trim() || null,
      }));
      const updated = await api.updateDocumentFields(selected.id, payload);
      selectDoc(updated);
      setNotices((prev) => prev.map((d) => (d.id === updated.id ? updated : d)));
      setFieldSaveMessage(copy.savedMsg);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Notice field edits could not be saved.");
    } finally {
      setSavingFields(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">{copy.title}</h2>
          <p className="text-xs text-slate-500">
            {copy.subtitle}
          </p>
        </div>
        {samples.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs text-slate-500">{copy.sampleNotices}</span>
            {samples
              .filter((s) => s.filename.includes("Notice"))
              .map((s) => (
                <a
                  key={s.filename}
                  href={`/api/documents/samples/${s.filename}`}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Download className="h-3 w-3" />
                  {s.filename}
                </a>
              ))}
          </div>
        )}
      </div>

      {/* Upload + Paste Row */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card className="p-5">
          <h3 className="text-sm font-semibold text-slate-900">{copy.uploadHeading}</h3>
          <p className="mt-0.5 text-xs text-slate-500">
            {copy.uploadSub}
          </p>
          <label className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 px-4 py-7 text-center hover:border-[#0F294A] hover:bg-slate-50 transition">
            <Upload className="h-6 w-6 text-[#0F294A]" />
            <span className="mt-2 text-xs font-medium text-slate-700">
              {uploading ? copy.uploading : copy.chooseFile}
            </span>
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
              onChange={handleFileUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>
        </Card>

        <Card className="p-5 flex flex-col">
          <h3 className="text-sm font-semibold text-slate-900">{copy.pasteHeading}</h3>
          <textarea
            rows={4}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder={copy.pastePlaceholder}
            className="mt-3 w-full flex-1 rounded-lg border border-slate-300 p-3 text-xs focus:border-[#0F294A] focus:outline-none"
          />
          <div className="mt-3 flex justify-end">
            <button
              onClick={handleTextAnalyse}
              disabled={uploading || !rawText.trim()}
              className="rounded-lg bg-[#0F294A] px-4 py-1.5 text-xs font-medium text-white hover:bg-[#173a66] disabled:opacity-50 cursor-pointer"
            >
              {copy.extractBtn}
            </button>
          </div>
        </Card>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-xs text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <LoadingState label={copy.loading} />
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          {/* Notice List */}
          <Card className="p-4 space-y-2 h-fit">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              {copy.uploadedList} ({notices.length})
            </h3>
            {notices.map((n) => (
              <button
                key={n.id}
                onClick={() => selectDoc(n)}
                className={`w-full rounded-lg border p-3 text-left transition cursor-pointer ${
                  selected?.id === n.id
                    ? "border-[#0F294A] bg-slate-50"
                    : "border-slate-200 hover:bg-slate-50"
                }`}
              >
                <div className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-[#0F294A] shrink-0" />
                  <span className="truncate text-xs font-semibold text-slate-900">
                    {n.original_filename}
                  </span>
                </div>
                <p className="mt-1 text-[11px] text-slate-500">
                  OCR: {n.ocr_engine} • {formatDateTime(n.uploaded_at)}
                </p>
              </button>
            ))}
          </Card>

          {/* Analysis Result */}
          {selected && (
            <div className="lg:col-span-2 space-y-5">
              {selected.sufficient_info === false && (
                <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                  <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" />
                  <div>
                    <span className="font-semibold">{copy.limitedInfo}</span> {copy.limitedDesc}
                  </div>
                </div>
              )}
              {selected.ai_error && (
                <div role="alert" className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
                  {selected.ai_error}
                </div>
              )}
              {selected.explanation_mode === "local-evidence-only" && (
                <div className="rounded-lg border border-blue-200 bg-blue-50 px-4 py-2.5 text-xs text-blue-900">
                  {copy.localOnlyNotice}
                </div>
              )}

              {/* Two Core Sections: Original vs Simple Explanation */}
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <Card className="p-4">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    {copy.origHeading}
                  </h4>
                  <p className="mt-2 text-xs leading-relaxed text-slate-700">
                    {selected.extracted_summary || copy.noSummary}
                  </p>
                </Card>
                <Card className="p-4 border-teal-200 bg-teal-50/30">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-teal-800">
                      {copy.simpleHeading}
                    </h4>
                    {selected.ai_explanation && (
                      <div className="flex items-center gap-1.5 text-[11px]">
                        <button
                          type="button"
                          disabled={loadingAudio}
                          onClick={toggleListenExplanation}
                          className={`inline-flex items-center gap-1 rounded px-2 py-0.5 border cursor-pointer disabled:opacity-50 ${
                            isSpeaking
                              ? "border-[#0F294A] bg-[#0F294A]/10 text-[#0F294A] font-medium"
                              : "border-teal-300 bg-white text-teal-800 hover:bg-teal-50"
                          }`}
                        >
                          {loadingAudio ? (
                            <>
                              <Volume2 className="h-3 w-3 animate-pulse" />
                              {audioCopy.loading}
                            </>
                          ) : isSpeaking ? (
                            isPaused ? (
                              <>
                                <Play className="h-3 w-3" />
                                {audioCopy.resume}
                              </>
                            ) : (
                              <>
                                <Pause className="h-3 w-3" />
                                {audioCopy.pause}
                              </>
                            )
                          ) : (
                            <>
                              <Volume2 className="h-3 w-3" />
                              {audioCopy.listen}
                            </>
                          )}
                        </button>
                        {isSpeaking && (
                          <button
                            type="button"
                            onClick={stopAudio}
                            className="inline-flex items-center gap-1 rounded border border-slate-200 bg-white px-1.5 py-0.5 text-slate-600 hover:bg-red-50 hover:text-red-600 cursor-pointer"
                          >
                            <Square className="h-2.5 w-2.5 fill-current" />
                            {audioCopy.stop}
                          </button>
                        )}
                        <select
                          value={playbackRate}
                          onChange={(e) => handleRateChange(Number(e.target.value))}
                          aria-label="Voice playback speed"
                          className="rounded border border-teal-200 bg-white px-1 py-0.5 text-[10px] text-slate-700 cursor-pointer"
                        >
                          {SPEED_OPTIONS.map((rate) => (
                            <option key={rate} value={rate}>
                              {rate === 1 ? "1.0x" : `${rate}x`}
                            </option>
                          ))}
                        </select>
                      </div>
                    )}
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-slate-800">
                    {translating ? `${displayedExplanation} ...` : displayedExplanation || copy.noExplanation}
                  </p>
                </Card>
              </div>

              {/* What should I do next? */}
              <Card className="p-5">
                <h4 className="text-sm font-semibold text-slate-900">{copy.nextHeading}</h4>
                <ul className="mt-3 space-y-2">
                  {selected.next_steps.map((step, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs text-slate-700">
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-600 mt-0.5" />
                      <span>{step}</span>
                    </li>
                  ))}
                </ul>
              </Card>

              {/* Extracted Structured Fields (Editable) */}
              <Card className="p-5">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <h4 className="text-sm font-semibold text-slate-900">{copy.fieldsHeading}</h4>
                    <p className="text-xs text-slate-500">
                      {copy.fieldsSub}
                    </p>
                  </div>
                  <button
                    onClick={saveFieldEdits}
                    disabled={savingFields}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-[#0F294A] px-3 py-1.5 text-xs font-medium text-white hover:bg-[#173a66] cursor-pointer"
                  >
                    <Save className="h-3.5 w-3.5" />
                    {savingFields ? copy.saving : copy.saveEdits}
                  </button>
                </div>
                {fieldSaveMessage && (
                  <p role="status" className="mb-3 rounded-lg border border-teal-200 bg-teal-50 px-3 py-2 text-xs text-teal-900">
                    {fieldSaveMessage}
                  </p>
                )}
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {Object.keys(fieldLabels).map((key) => {
                    const extractedField = selected.extracted_fields.find((field) => field.field_name === key);
                    const usedOcr = selected.ocr_engine.includes("rapidocr");
                    return (
                    <div key={key}>
                      <label className="block text-[11px] font-medium text-slate-600">
                        <span>{fieldLabels[key]}</span>
                        {extractedField?.edited_by_merchant ? (
                          <span className="ml-2 font-normal text-blue-700">Edited by you</span>
                        ) : extractedField?.field_value ? (
                          <span className={`ml-2 font-normal ${usedOcr && extractedField.confidence < 0.75 ? "text-amber-700" : "text-slate-500"}`}>
                            {usedOcr
                              ? extractedField.confidence < 0.75
                                ? "Low OCR confidence"
                                : `OCR confidence ${Math.round(extractedField.confidence * 100)}%`
                              : selected.ocr_engine === "plain-text"
                                ? "From pasted text"
                                : "Extracted from PDF text"}
                          </span>
                        ) : null}
                      </label>
                      <input
                        type="text"
                        value={editedValues[key] ?? ""}
                        placeholder={copy.notFound}
                        onChange={(e) =>
                          setEditedValues((prev) => ({ ...prev, [key]: e.target.value }))
                        }
                        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs text-slate-900 focus:border-[#0F294A] focus:outline-none"
                      />
                    </div>
                    );
                  })}
                </div>

                <details className="mt-4">
                  <summary className="cursor-pointer text-xs font-medium text-slate-500 hover:text-slate-800">
                    {copy.rawOcr} ({selected.ocr_engine})
                  </summary>
                  <pre className="mt-2 max-h-48 overflow-y-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100 whitespace-pre-wrap">
                    {selected.ocr_text || copy.noRawText}
                  </pre>
                </details>
              </Card>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
