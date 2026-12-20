export type UserRole = "merchant" | "admin";
export type LanguageCode = "en" | "hi" | "kn";

export interface MerchantProfile {
  id: number;
  business_name: string;
  owner_name: string;
  category: string;
  phone: string;
  email: string;
  address: string;
  city: string;
  state: string;
  gstin?: string;
  masked_bank_account: string;
  bank_name: string;
  upi_id: string;
  avg_ticket_size: number;
  daily_avg_txns: number;
}

export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  preferred_language: LanguageCode;
  dpdp_consent_at?: string | null;
  dpdp_purpose?: string | null;
  merchant: MerchantProfile | null;
}

export interface Transaction {
  id: number;
  txn_ref: string;
  timestamp: string;
  amount: number;
  payer_id: string;
  payer_name?: string;
  payment_method: string;
  status: string;
  is_first_time_payer: boolean;
  refund_count_30d: number;
  cashback_request_flag: boolean;
  txns_in_last_hour: number;
  risk_score: number;
  risk_level: "Low Risk" | "Needs Review" | "High Risk";
  risk_explanation: string;
  is_simulated: boolean;
}

export interface RiskAlert {
  id: number;
  transaction_id: number;
  severity: "low" | "medium" | "high";
  title: string;
  description: string;
  acknowledged: boolean;
  created_at: string;
}

export interface ExtractedField {
  id: number;
  field_name: string;
  field_value: string | null;
  confidence: number;
  is_masked: boolean;
  edited_by_merchant: boolean;
}

export interface DocumentItem {
  id: number;
  case_id: number | null;
  doc_type: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  ocr_text: string;
  ocr_engine: string;
  extracted_summary: string | null;
  ai_explanation: string | null;
  next_steps: string[];
  uploaded_at: string;
  extracted_fields: ExtractedField[];
  sufficient_info?: boolean;
  missing_fields?: string[];
  provider_used?: string;
  explanation_mode?: "ai-assisted" | "local-evidence-only" | null;
  ai_error?: string | null;
}

export interface EvidenceMatch {
  id: number;
  document_id: number;
  document_name: string;
  doc_type: string;
  transaction_id: number;
  txn_ref: string;
  txn_amount: number;
  case_id: number | null;
  match_status: "Matched" | "Partially matched" | "Unmatched" | "Requires manual verification";
  match_score: number;
  explanation: string;
  comparison_details: Record<
    string,
    {
      matched?: boolean | "partial";
      state?: "matched" | "partial" | "conflict" | "missing" | "not_found";
      doc?: string | number | null;
      txn?: string | number | null;
    }
  >;
  merchant_confirmed: "pending" | "confirmed" | "rejected";
  updated_at: string;
}

export interface CaseSummaryItem {
  id: number;
  case_ref: string;
  title: string;
  status: string;
  internal_review_status: string;
  freeze_amount: number | null;
  bank_name: string | null;
  notice_ref: string | null;
  transaction_ref: string | null;
  documents_collected: number;
  pending_actions: string[];
  case_file_approved: boolean;
  is_simulated_submission: boolean;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: number;
  sender: "user" | "assistant";
  language: LanguageCode;
  content: string;
  attachments: string[];
  provider_used?: string | null;
  created_at: string;
}
