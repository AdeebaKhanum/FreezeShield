import React, { useState } from "react";
import { Shield, Lock, Mail, ArrowRight, Store, UserCheck, Info, UserPlus, Building2, Phone, Landmark } from "lucide-react";
import { api, setToken } from "../lib/api";
import { AuthUser } from "../types";

const BUSINESS_CATEGORIES = [
  "Grocery & General Store",
  "Electronics & Mobile",
  "Pharmacy & Medical",
  "Restaurant & Cafe",
  "Textiles & Apparel",
  "Hardware & Supplies",
  "Services & Other",
];

export function LoginPage({ onLogin }: { onLogin: (user: AuthUser) => void }) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("meena@meenastores.in");
  const [password, setPassword] = useState("Meena@2026");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Registration state
  const [regForm, setRegForm] = useState({
    full_name: "",
    email: "",
    password: "",
    business_name: "",
    category: "Grocery & General Store",
    phone: "",
    city: "Bengaluru",
    state: "Karnataka",
    address: "",
    bank_name: "HDFC Bank",
    account_number: "",
    upi_id: "",
    gstin: "",
    avg_ticket_size: "500",
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.login(email, password);
      setToken(res.access_token);
      onLogin(res.user);
    } catch (err: any) {
      setError(err.message || "Sign in failed");
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.register({
        email: regForm.email,
        password: regForm.password,
        full_name: regForm.full_name,
        business_name: regForm.business_name,
        category: regForm.category,
        phone: regForm.phone,
        address: regForm.address || `${regForm.city}, ${regForm.state}`,
        city: regForm.city,
        state: regForm.state,
        gstin: regForm.gstin || undefined,
        bank_name: regForm.bank_name,
        account_number: regForm.account_number,
        upi_id: regForm.upi_id || undefined,
        avg_ticket_size: Number(regForm.avg_ticket_size) || 500,
      });
      setToken(res.access_token);
      onLogin(res.user);
    } catch (err: any) {
      setError(err.message || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = (role: "merchant" | "admin") => {
    if (role === "merchant") {
      setEmail("meena@meenastores.in");
      setPassword("Meena@2026");
    } else {
      setEmail("admin@freezeshield.in");
      setPassword("Admin@2026");
    }
    setError("");
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-center py-10 px-4 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-lg">
        <div className="flex items-center justify-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#0F294A] text-white shadow-sm">
            <Shield className="h-5 w-5" />
          </div>
          <div>
            <span className="text-xl font-bold tracking-tight text-[#0F294A]">Paytm for Business</span>
            <span className="ml-2 rounded bg-teal-50 px-1.5 py-0.5 text-[11px] font-semibold text-teal-700 ring-1 ring-teal-200">
              Freeze Shield feature prototype
            </span>
          </div>
        </div>
        <p className="mt-2 text-center text-sm text-slate-600">
          AI case assistance for merchant payment holds and bank notices.
        </p>
      </div>

      <div className={`mt-7 sm:mx-auto sm:w-full ${mode === "register" ? "sm:max-w-xl" : "sm:max-w-md"}`}>
        <div className="rounded-xl border border-slate-200 bg-white px-6 py-7 shadow-sm sm:px-8">
          {/* Mode Tabs */}
          <div className="mb-5 grid grid-cols-2 rounded-lg bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError("");
              }}
              className={`rounded-md py-2 text-xs font-semibold transition cursor-pointer ${
                mode === "login"
                  ? "bg-white text-[#0F294A] shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Sign In (Demo / Existing)
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError("");
              }}
              className={`flex items-center justify-center gap-1.5 rounded-md py-2 text-xs font-semibold transition cursor-pointer ${
                mode === "register"
                  ? "bg-white text-[#0F294A] shadow-xs"
                  : "text-slate-600 hover:text-slate-900"
              }`}
            >
              <UserPlus className="h-3.5 w-3.5" />
              Create Merchant Profile
            </button>
          </div>

          {mode === "login" ? (
            <>
              <h1 className="text-lg font-semibold text-slate-900">Sign in to your workspace</h1>
              <p className="mt-1 text-xs text-slate-500">
                Use prefetched Meena Stores / Ops Admin demo data or sign in to your prototype merchant profile.
              </p>

              <div className="mt-4 grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  onClick={() => fillDemo("merchant")}
                  className={`flex items-center justify-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-medium transition cursor-pointer ${
                    email === "meena@meenastores.in"
                      ? "border-[#0F294A] bg-slate-50 text-[#0F294A]"
                      : "border-slate-200 text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  <Store className="h-3.5 w-3.5" />
                  Meena Stores (Demo)
                </button>
                <button
                  type="button"
                  onClick={() => fillDemo("admin")}
                  className={`flex items-center justify-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-medium transition cursor-pointer ${
                    email === "admin@freezeshield.in"
                      ? "border-[#0F294A] bg-slate-50 text-[#0F294A]"
                      : "border-slate-200 text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  <UserCheck className="h-3.5 w-3.5" />
                  Ops Admin
                </button>
              </div>

              <form className="mt-5 space-y-4" onSubmit={handleSubmit}>
                <div>
                  <label className="block text-xs font-medium text-slate-700">Email address</label>
                  <div className="relative mt-1">
                    <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-[#0F294A] focus:outline-none focus:ring-1 focus:ring-[#0F294A]"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-700">Password</label>
                  <div className="relative mt-1">
                    <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                    <input
                      type="password"
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-[#0F294A] focus:outline-none focus:ring-1 focus:ring-[#0F294A]"
                    />
                  </div>
                </div>

                {error && (
                  <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                    {error}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#0F294A] px-4 py-2.5 text-sm font-medium text-white shadow-xs hover:bg-[#173a66] disabled:opacity-60 cursor-pointer"
                >
                  {loading ? "Signing in..." : "Sign in"}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>
            </>
          ) : (
            <>
              <h1 className="text-lg font-semibold text-slate-900">Create your merchant profile</h1>
              <p className="mt-1 text-xs text-slate-500">
                Start with a clean workspace for your own store, bank details, transactions, OCR notices, and case files.
              </p>

              <form className="mt-5 space-y-3.5" onSubmit={handleRegister}>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Owner Full Name *</label>
                    <input
                      type="text"
                      required
                      placeholder="e.g. Kiran Kumar"
                      value={regForm.full_name}
                      onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Business / Store Name *</label>
                    <div className="relative mt-1">
                      <Building2 className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                      <input
                        type="text"
                        required
                        placeholder="e.g. Kiran Electronics"
                        value={regForm.business_name}
                        onChange={(e) => setRegForm({ ...regForm, business_name: e.target.value })}
                        className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-[#0F294A] focus:outline-none"
                      />
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Email Address *</label>
                    <input
                      type="email"
                      required
                      placeholder="owner@business.in"
                      value={regForm.email}
                      onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Password (min 6 chars) *</label>
                    <input
                      type="password"
                      required
                      minLength={6}
                      placeholder="••••••••"
                      value={regForm.password}
                      onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Business Category *</label>
                    <select
                      value={regForm.category}
                      onChange={(e) => setRegForm({ ...regForm, category: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
                    >
                      {BUSINESS_CATEGORIES.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Phone Number *</label>
                    <div className="relative mt-1">
                      <Phone className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                      <input
                        type="text"
                        required
                        placeholder="+91 98765 43210"
                        value={regForm.phone}
                        onChange={(e) => setRegForm({ ...regForm, phone: e.target.value })}
                        className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-[#0F294A] focus:outline-none"
                      />
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Bank Name *</label>
                    <div className="relative mt-1">
                      <Landmark className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                      <input
                        type="text"
                        required
                        placeholder="e.g. HDFC Bank"
                        value={regForm.bank_name}
                        onChange={(e) => setRegForm({ ...regForm, bank_name: e.target.value })}
                        className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-[#0F294A] focus:outline-none"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Bank Account No. (auto-masked) *</label>
                    <input
                      type="text"
                      required
                      minLength={4}
                      placeholder="e.g. 501002349812"
                      value={regForm.account_number}
                      onChange={(e) => setRegForm({ ...regForm, account_number: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-700">City</label>
                    <input
                      type="text"
                      value={regForm.city}
                      onChange={(e) => setRegForm({ ...regForm, city: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700">UPI ID (optional)</label>
                    <input
                      type="text"
                      placeholder="store@paytm"
                      value={regForm.upi_id}
                      onChange={(e) => setRegForm({ ...regForm, upi_id: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700">Avg Ticket (₹)</label>
                    <input
                      type="number"
                      min={1}
                      value={regForm.avg_ticket_size}
                      onChange={(e) => setRegForm({ ...regForm, avg_ticket_size: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0F294A] focus:outline-none"
                    />
                  </div>
                </div>

                {error && (
                  <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
                    {error}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#0F294A] px-4 py-2.5 text-sm font-medium text-white shadow-xs hover:bg-[#173a66] disabled:opacity-60 cursor-pointer"
                >
                  {loading ? "Creating profile..." : "Create Profile & Enter Workspace"}
                  <ArrowRight className="h-4 w-4" />
                </button>
              </form>
            </>
          )}

          <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-3 text-[11px] text-slate-600 flex gap-2">
            <Info className="h-4 w-4 shrink-0 text-slate-400 mt-0.5" />
            <div>
              <span className="font-medium text-slate-700">Prototype demo:</span>{" "}
              Meena Stores includes fictional sample data; new profiles start empty. Payments, notices, and external statuses are simulated—there is no live Paytm or bank connection. Only banks/authorities can lift account holds.
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
