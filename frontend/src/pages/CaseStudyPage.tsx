import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  BadgeIndianRupee,
  BrainCircuit,
  Cloud,
  CheckCircle2,
  CircleHelp,
  Database,
  FileText,
  HandHeart,
  Landmark,
  MapPin,
  MessageCircle,
  Server,
  Shield,
  Sparkles,
  Smartphone,
  Users,
} from "lucide-react";
import { api } from "../lib/api";
import { Card, LoadingState, formatINR } from "../components/ui";

interface Props {
  onBack: () => void;
}

export function CaseStudyPage({ onBack }: Props) {
  const [pitch, setPitch] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getPitch().then(setPitch).catch((err: Error) => setError(err.message || "Could not load the case study."));
  }, []);

  if (error) {
    return (
      <div className="space-y-4">
        <button type="button" onClick={onBack} className="inline-flex items-center gap-2 text-sm font-semibold text-blue-800">
          <ArrowLeft className="h-4 w-4" /> Back to Paytm for Business
        </button>
        <Card className="p-5 text-sm text-red-700">{error}</Card>
      </div>
    );
  }
  if (!pitch) return <LoadingState label="Loading product case study..." />;

  const market = pitch.size_of_prize;
  const business = market.business_case;
  const som = market.som_five_year;
  const capture = market.market_capture_12_24_month;
  const pilot = pitch.pilot;
  const metric = pilot.primary_metric;
  const financial = pitch.financial_model;
  const journeyIcons = [AlertTriangle, MapPin, Shield, FileText, Landmark];

  return (
    <div className="space-y-5 pb-24 lg:pb-6">
      <div className="flex items-center justify-between gap-3">
        <button type="button" onClick={onBack} className="inline-flex items-center gap-2 text-sm font-semibold text-blue-800">
          <ArrowLeft className="h-4 w-4" /> Paytm for Business
        </button>
        <span className="rounded-full bg-blue-50 px-3 py-1 text-[10px] font-bold tracking-wide text-blue-800">
          PRODUCT CASE STUDY
        </span>
      </div>

      <Card className="overflow-hidden">
        <div className="bg-[#063b81] px-5 py-6 text-white sm:px-7">
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-blue-100">Merchant support feature proposal</p>
          <h1 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">{pitch.product_name}</h1>
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-blue-50">{pitch.positioning}</p>
          <div className="mt-4 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5 text-xs font-medium ring-1 ring-white/15">
            <Shield className="h-4 w-4" /> Not a live Paytm integration
          </div>
          <p className="mt-4 text-xs font-semibold text-blue-100">{pitch.team.name} · {pitch.team.theme}</p>
          <p className="mt-1 text-[11px] text-blue-100/80">{pitch.team.members.join(" · ")}</p>
        </div>
        <div className="grid gap-3 p-4 sm:grid-cols-3 sm:p-5">
          {pitch.cross_cutting_plays.map((play: any) => (
            <div key={play.name} className="rounded-xl bg-slate-50 p-4">
              <p className="text-sm font-bold text-slate-900">{play.name}</p>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{play.description}</p>
            </div>
          ))}
        </div>
        <div className="border-t border-blue-100 bg-gradient-to-br from-blue-50 to-white p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-blue-800">The product's signature mechanic</p>
              <h2 className="mt-1 text-lg font-bold text-slate-950">{pitch.signature_mechanic.name}</h2>
              <p className="mt-1 max-w-3xl text-xs leading-relaxed text-slate-600">{pitch.signature_mechanic.promise}</p>
            </div>
            <span className="rounded-full bg-white px-3 py-1 text-[10px] font-bold text-blue-900 ring-1 ring-blue-200">
              Not another fraud score
            </span>
          </div>
          <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {pitch.signature_mechanic.steps.map((step: any, index: number) => (
              <div key={step.name} className="rounded-lg border border-blue-100 bg-white p-3">
                <p className="text-[10px] font-bold uppercase tracking-wide text-blue-800">0{index + 1} · {step.name}</p>
                <p className="mt-1 text-[11px] leading-relaxed text-slate-600">{step.detail}</p>
              </div>
            ))}
          </div>
          <p className="mt-3 rounded-lg border-l-2 border-blue-700 bg-white/80 px-3 py-2 text-xs leading-relaxed text-slate-700">
            <b>Why it stands out:</b> {pitch.signature_mechanic.difference}
          </p>
        </div>
      </Card>

      <Card className="p-5">
        <div className="flex items-center gap-2">
          <MapPin className="h-4 w-4 text-blue-800" />
          <h2 className="text-sm font-bold text-slate-900">Merchant journey · problem to Paytm support</h2>
        </div>
        <p className="mt-1 text-xs text-slate-500">
          Proposed discovery and support route; Paytm placement is not approved or live.
        </p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
          {pitch.journey_map.map((step: any, index: number) => {
            const StepIcon = journeyIcons[index] || Activity;
            return (
              <div key={step.stage} className="relative rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div className="flex items-center gap-2">
                  <span className="flex h-8 w-8 items-center justify-center rounded-full bg-blue-100 text-blue-900">
                    <StepIcon className="h-4 w-4" />
                  </span>
                  <span className="text-[10px] font-bold uppercase tracking-wide text-blue-800">0{index + 1}</span>
                </div>
                <p className="mt-3 text-xs font-bold text-slate-900">{step.stage}</p>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">{step.merchant}</p>
                <p className="mt-2 border-t border-slate-200 pt-2 text-[10px] leading-relaxed text-slate-500">{step.touchpoint}</p>
                {index < pitch.journey_map.length - 1 && (
                  <ArrowRight aria-hidden="true" className="absolute -right-3 top-1/2 z-10 hidden h-5 w-5 -translate-y-1/2 text-blue-700 xl:block" />
                )}
              </div>
            );
          })}
        </div>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 text-blue-800" />
            <h2 className="text-sm font-bold text-slate-900">Customer and problem</h2>
          </div>
          <p className="mt-3 text-sm font-semibold text-slate-800">{pitch.customer.segment}</p>
          <p className="mt-2 text-xs leading-relaxed text-slate-600">{pitch.customer.problem}</p>
          <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
            <b>Evidence status:</b> {pitch.customer.evidence_status} {pitch.customer.prototype_evidence}
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-blue-800" />
            <h2 className="text-sm font-bold text-slate-900">Why AI is the product</h2>
          </div>
          <p className="mt-3 text-xs leading-relaxed text-slate-600">{pitch.ai_is_core.test}</p>
          <ul className="mt-3 space-y-2">
            {pitch.ai_is_core.ai_jobs.map((job: string) => (
              <li key={job} className="flex gap-2 text-xs leading-relaxed text-slate-700">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                <span>{job}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-600">
            {pitch.ai_is_core.prototype_boundary}
          </p>
          <p className="mt-2 text-xs font-semibold text-amber-800">{pitch.ai_is_core.risk_scoring}</p>
        </Card>
      </div>

      <Card className="p-5">
        <div className="flex items-center gap-2">
          <Users className="h-4 w-4 text-blue-800" />
          <h2 className="text-sm font-bold text-slate-900">Three related merchant segments</h2>
        </div>
        <p className="mt-1 text-xs text-slate-500">A testable sequence, not three validated markets. Start with the beachhead.</p>
        <div className="mt-3 grid gap-3 lg:grid-cols-3">
          {pitch.target_segments.map((segment: any) => (
            <div key={segment.name} className="rounded-xl border border-slate-200 bg-white p-4">
              <span className="rounded-full bg-blue-50 px-2 py-1 text-[9px] font-bold uppercase text-blue-800">{segment.priority}</span>
              <h3 className="mt-3 text-sm font-bold text-slate-900">{segment.name}</h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">{segment.examples}</p>
              <p className="mt-2 text-xs leading-relaxed text-slate-700">{segment.reason}</p>
              <p className="mt-2 border-t border-slate-100 pt-2 text-[10px] leading-relaxed text-amber-800">{segment.evidence_status}</p>
            </div>
          ))}
        </div>
        <div className="mt-4 rounded-xl bg-slate-50 p-4">
          <p className="text-xs font-bold text-slate-900">How we would reach and convince them</p>
          <div className="mt-3 grid gap-3 lg:grid-cols-3">
            {pitch.go_to_market.channels.map((channel: any) => (
              <div key={channel.channel} className="rounded-lg border border-slate-200 bg-white p-3">
                <p className="text-xs font-bold text-slate-900">{channel.channel}</p>
                <p className="mt-1 text-[10px] leading-relaxed text-amber-800">{channel.status}</p>
                <p className="mt-2 text-xs leading-relaxed text-slate-600">“{channel.message}”</p>
              </div>
            ))}
          </div>
          <p className="mt-3 text-[11px] leading-relaxed text-slate-600">{pitch.go_to_market.ethical_guardrail}</p>
        </div>
      </Card>

      <Card className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <Server className="h-4 w-4 text-blue-800" />
              <h2 className="text-sm font-bold text-slate-900">Technical architecture · proposed, not deployed</h2>
            </div>
            <p className="mt-1 text-xs text-slate-500">Device → app/API → case services → protected data → approved AI API</p>
          </div>
          <span className="rounded-full bg-amber-50 px-3 py-1 text-[10px] font-bold text-amber-900">No production cloud or Paytm integration exists</span>
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
          {[
            { title: "Merchant device", icon: Smartphone, body: "React/TypeScript web UI; language and purpose-specific consent." },
            { title: "Support entry + API", icon: Cloud, body: "Paytm support placement is proposed; authenticated FastAPI service handles access." },
            { title: "Case services", icon: BrainCircuit, body: "OCR worker, merchant-scoped tools, deterministic evidence matcher and AI orchestration." },
            { title: "Protected storage", icon: Database, body: "Local SQLite/files in demo; managed PostgreSQL + encrypted object store in the reference design." },
          ].map((node, index, nodes) => {
            const NodeIcon = node.icon;
            return (
              <div key={node.title} className="relative rounded-xl border border-blue-100 bg-blue-50/50 p-3">
                <NodeIcon className="h-5 w-5 text-blue-800" />
                <p className="mt-2 text-xs font-bold text-slate-900">{node.title}</p>
                <p className="mt-1 text-[10px] leading-relaxed text-slate-600">{node.body}</p>
                {index < nodes.length - 1 && <ArrowRight aria-hidden="true" className="absolute -right-3 top-1/2 z-10 hidden h-5 w-5 -translate-y-1/2 text-blue-700 xl:block" />}
              </div>
            );
          })}
        </div>
        <div className="mt-3 grid gap-3 lg:grid-cols-2">
          <div className="rounded-xl border border-cyan-200 bg-cyan-50 p-4">
            <div className="flex items-center gap-2">
              <MessageCircle className="h-4 w-4 text-blue-800" />
              <p className="text-xs font-bold text-slate-900">Separate outbound call · external AI SaaS</p>
            </div>
            <p className="mt-2 text-[10px] leading-relaxed text-slate-600">
              The case-service backend—not the database—sends only minimized, consented context to configured Groq/Gemini APIs and returns the response for source review. Provider terms and deployment approval are still required.
            </p>
          </div>
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
            <p className="text-xs font-bold text-slate-900">Data boundary</p>
            <p className="mt-2 text-[10px] leading-relaxed text-slate-700">
              {pitch.technical_architecture.hosting_boundary} Never send real merchant data through an unapproved provider.
            </p>
          </div>
        </div>
        <div className="mt-3 grid gap-3 lg:grid-cols-2">
          <div className="rounded-lg bg-slate-50 p-3">
            <p className="text-xs font-bold text-slate-900">Current local prototype</p>
            <ul className="mt-2 space-y-1 text-[10px] leading-relaxed text-slate-600">
              {pitch.technical_architecture.prototype_stack.map((item: string) => <li key={item}>• {item}</li>)}
            </ul>
          </div>
          <div className="rounded-lg bg-slate-50 p-3">
            <p className="text-xs font-bold text-slate-900">IaaS/PaaS and SaaS reference</p>
            <p className="mt-2 text-[10px] leading-relaxed text-slate-600">{pitch.technical_architecture.production_reference}</p>
            <p className="mt-2 text-[10px] leading-relaxed text-amber-800">{pitch.technical_architecture.hosting_boundary}</p>
          </div>
        </div>
      </Card>

      <Card className="p-5">
        <div className="flex items-center gap-2">
          <BadgeIndianRupee className="h-4 w-4 text-blue-800" />
          <h2 className="text-sm font-bold text-slate-900">Size of prize and business case</h2>
        </div>
        <p className="mt-2 text-xs leading-relaxed text-slate-600">{market.target_segment}</p>
        <div className="mt-3 flex gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs leading-relaxed text-amber-900">
          <CircleHelp className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{market.market_method} Source note: {market.reported_market_context.source_note}</span>
        </div>
        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">TAM reference · broad ceiling</p>
            <p className="mt-1 text-xl font-bold text-slate-900">{(market.tam_reference.merchant_count / 10_000_000).toFixed(2)} crore merchants</p>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-500">Theoretical 100%-paid ceiling: ₹{market.tam_reference.annual_gross_value_crore.toFixed(2)} crore/year; not a forecast.</p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">SAM · planning sensitivity</p>
            <p className="mt-1 text-xl font-bold text-slate-900">
              {(market.sam.merchant_range[0] / 1_000_000).toFixed(2)}–{(market.sam.merchant_range[1] / 1_000_000).toFixed(2)}M
            </p>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-500">Base {(market.sam.base_merchant_count / 1_000_000).toFixed(2)}M; 10–30% screen of TAM. Unverified.</p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-500">SOM · five-year funnel scenario</p>
            <p className="mt-1 text-xl font-bold text-slate-900">
              {som.paid_account_range[0].toLocaleString("en-IN")}–{som.paid_account_range[1].toLocaleString("en-IN")} paid
            </p>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-500">Reach × paid conversion; base 20,000 = {(som.base_share_of_sam * 100).toFixed(2)}% of SAM midpoint.</p>
          </div>
        </div>
        <div className="mt-3 rounded-xl border border-blue-100 bg-blue-50/60 p-4">
          <p className="text-xs font-bold text-blue-950">Why these guesstimates are shown</p>
          <p className="mt-1 text-xs leading-relaxed text-slate-700">{market.sam.rationale} SOM base funnel: {som.base_reached_merchants.toLocaleString("en-IN")} merchants reached × {(som.base_paid_conversion * 100).toFixed(0)}% paid conversion = {som.base_paid_accounts.toLocaleString("en-IN")} paid accounts. Both reach and conversion are untested planning assumptions.</p>
          <p className="mt-2 text-[10px] leading-relaxed text-slate-600">{som.reached_merchants_rationale} {som.paid_conversion_rationale}</p>
        </div>
        <div className="mt-3 rounded-xl border border-emerald-100 bg-emerald-50/50 p-4">
          <p className="text-xs font-bold text-emerald-950">12–24-month market-capture scenario · not a forecast</p>
          <p className="mt-1 text-[10px] leading-relaxed text-slate-600">{capture.basis} {capture.adoption_basis}</p>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {capture.horizons.map((horizon: any) => (
              <div key={horizon.months} className="rounded-lg bg-white p-3">
                <p className="text-xs font-bold text-slate-900">By month {horizon.months} · cumulative</p>
                <p className="mt-1 text-[11px] leading-relaxed text-slate-700">
                  Reach needed: {horizon.reached_merchants_range[0].toLocaleString("en-IN")}–{horizon.reached_merchants_range[1].toLocaleString("en-IN")} · base {horizon.base_reached_merchants.toLocaleString("en-IN")}
                </p>
                <p className="mt-1 text-[11px] leading-relaxed text-slate-700">
                  Paid adoption: {(horizon.paid_conversion_range[0] * 100).toFixed(0)}–{(horizon.paid_conversion_range[1] * 100).toFixed(0)}% · target {horizon.target_paid_accounts.toLocaleString("en-IN")} accounts
                </p>
                <p className="mt-1 text-[11px] font-semibold text-emerald-900">
                  Expected base-SAM share: {(horizon.target_paid_share_of_sam * 100).toFixed(2)}%
                </p>
              </div>
            ))}
          </div>
          <p className="mt-2 text-[10px] leading-relaxed text-slate-500">{capture.market_share_basis}</p>
        </div>
        <div className="mt-3 rounded-xl bg-slate-50 p-4">
          <p className="text-xs font-bold text-slate-900">Optional ₹49/month hypothesis · base SOM run-rate</p>
          <p className="mt-1 text-xs leading-relaxed text-slate-600">{business.calculation}</p>
          <p className="mt-2 text-sm font-bold text-slate-900">
            ₹{(som.annual_gross_value_range_crore[0]).toFixed(2)}–₹{(som.annual_gross_value_range_crore[1]).toFixed(2)} crore gross run-rate range
          </p>
          <p className="mt-1 text-[11px] font-semibold text-slate-700">Base: ₹{business.base_som_annual_gross_run_rate_crore.toFixed(2)} crore at 20,000 accounts.</p>
          <p className="mt-1 text-[11px] text-slate-500">{business.core_service}</p>
          <p className="mt-1 text-[11px] text-slate-500">Price is an experiment, not evidence of willingness to pay. Source: supplied proposal, not independently rechecked.</p>
        </div>
      </Card>

      <Card className="p-5">
        <div className="flex items-center gap-2">
          <BadgeIndianRupee className="h-4 w-4 text-blue-800" />
          <h2 className="text-sm font-bold text-slate-900">Five-year finance model · assumption-based, not a forecast</h2>
        </div>
        <div className="mt-3 grid gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-200 p-4">
            <p className="text-xs font-bold text-slate-900">One-time production hardening estimate</p>
            <p className="mt-1 text-[10px] leading-relaxed text-slate-500">Values future build/launch work; current prototype is already built. Quote required.</p>
            <div className="mt-3 space-y-2">
              {financial.build_cost_lines.map((line: any) => (
                <div key={line.name} className="flex items-start justify-between gap-3 border-b border-slate-100 pb-2 text-[10px]">
                  <span><b className="text-slate-700">{line.name}</b><br /><span className="text-slate-500">{line.formula}</span></span>
                  <span className="shrink-0 font-semibold text-slate-900">{formatINR(line.amount_inr)}</span>
                </div>
              ))}
              <div className="flex justify-between text-xs"><span>Subtotal</span><b>{formatINR(financial.build_cost_subtotal_inr)}</b></div>
              <div className="flex justify-between text-xs"><span>20% contingency</span><b>{formatINR(financial.build_contingency_inr)}</b></div>
              <div className="flex justify-between border-t border-slate-200 pt-2 text-sm font-bold"><span>Initial build estimate</span><span>{formatINR(financial.initial_build_investment_inr)}</span></div>
            </div>
            <p className="mt-3 rounded-lg bg-amber-50 p-3 text-[10px] leading-relaxed text-amber-900">
              The 45-day validation budget of {formatINR(pilot.estimated_budget_inr)} is separate. Build, cloud and AI allowances are planning estimates, not vendor quotes.
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 p-4">
            <p className="text-xs font-bold text-slate-900">Unit economics and break-even check</p>
            <p className="mt-2 text-xs leading-relaxed text-slate-600">
              ₹{financial.monthly_price_inr}/month price − ₹{financial.variable_costs_per_paid_user_month.ai_cloud_ocr_inr} AI/cloud/OCR − ₹{financial.variable_costs_per_paid_user_month.human_support_inr} support = ₹{financial.contribution_per_user_month_inr} contribution per paid user/month.
            </p>
            <p className="mt-2 text-xs leading-relaxed text-slate-600">
              Year 5 fixed operating allowance {formatINR(financial.year_five_fixed_cost_inr)} ÷ (₹{financial.contribution_per_user_month_inr} × 12) = <b>{financial.operating_break_even_average_paid_users.toLocaleString("en-IN")} average paid accounts</b> for annual operating break-even.
            </p>
            <div className="mt-3 space-y-2">
              {financial.year_five_sensitivity.map((scenario: any) => (
                <div key={scenario.scenario} className="flex items-center justify-between gap-2 rounded-lg bg-slate-50 p-2 text-[10px]">
                  <span>{scenario.scenario}: {scenario.average_paid_users.toLocaleString("en-IN")} average paid users</span>
                  <b className={scenario.operating_result_inr >= 0 ? "text-emerald-800" : "text-red-800"}>
                    {scenario.operating_result_inr >= 0 ? "+" : "−"}{formatINR(Math.abs(scenario.operating_result_inr))}
                  </b>
                </div>
              ))}
            </div>
            <p className="mt-3 rounded-lg bg-blue-50 p-3 text-[10px] leading-relaxed text-blue-950">
              {financial.base_operating_break_even} {financial.high_case_operating_break_even} {financial.cumulative_payback}
            </p>
          </div>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[720px] border-collapse text-left text-[10px]">
            <thead className="bg-slate-100 text-slate-700">
              <tr>
                {["Year", "Avg paid users", "Gross revenue", "Operating cost", "Operating result", "Cumulative after build"].map((heading) => (
                  <th key={heading} className="p-2 font-bold">{heading}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {financial.annual_rows.map((row: any) => (
                <tr key={row.year} className="border-b border-slate-100">
                  <td className="p-2 font-semibold">Year {row.year}</td>
                  <td className="p-2">{row.avg_paid.toLocaleString("en-IN")}</td>
                  <td className="p-2">{formatINR(row.revenue_inr)}</td>
                  <td className="p-2">{formatINR(row.operating_cost_inr)}</td>
                  <td className={`p-2 font-semibold ${row.operating_result_inr >= 0 ? "text-emerald-800" : "text-red-800"}`}>
                    {row.operating_result_inr >= 0 ? "+" : "−"}{formatINR(Math.abs(row.operating_result_inr))}
                  </td>
                  <td className="p-2">{row.cumulative_cash_after_build_inr >= 0 ? "+" : "−"}{formatINR(Math.abs(row.cumulative_cash_after_build_inr))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-[10px] leading-relaxed text-slate-500">
          Average paid accounts × ₹49 × 12. Operating cost = team + outreach + compliance + estimated ₹20 per paid user/month. Excludes tax, payment fees, partner shares, free-user support and overruns; these results show the subscription-only case is not yet viable at base adoption.
        </p>
        <details className="mt-3 rounded-lg bg-slate-50 p-3">
          <summary className="cursor-pointer text-xs font-bold text-slate-800">Why these cost assumptions?</summary>
          <ul className="mt-2 list-disc space-y-1 pl-4 text-[10px] leading-relaxed text-slate-600">
            {financial.assumption_rationale.map((assumption: string) => <li key={assumption}>{assumption}</li>)}
          </ul>
        </details>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <div className="flex items-center gap-2">
            <Landmark className="h-4 w-4 text-blue-800" />
            <h2 className="text-sm font-bold text-slate-900">Why Paytm can win</h2>
          </div>
          <div className="mt-3 space-y-3">
            {pitch.why_paytm.map((item: any) => (
              <div key={item.advantage} className="border-l-2 border-blue-700 pl-3">
                <p className="text-xs font-bold text-slate-900">{item.advantage}</p>
                <p className="mt-0.5 text-xs leading-relaxed text-slate-600">{item.basis}</p>
              </div>
            ))}
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-blue-800" />
            <h2 className="text-sm font-bold text-slate-900">Full BFSI bundle and partner route</h2>
          </div>
          <p className="mt-1 text-xs text-slate-500">{pitch.bfsi_bundle.segment}</p>
          <div className="mt-3 space-y-3">
            {Object.entries(pitch.bfsi_bundle)
              .filter(([key]) => key !== "segment")
              .map(([key, value]: [string, any]) => (
                <div key={key} className="rounded-lg bg-slate-50 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-bold capitalize text-slate-900">{key.replace(/_/g, " ")}</p>
                    <span className="rounded-full bg-white px-2 py-0.5 text-[9px] font-bold uppercase text-slate-500 ring-1 ring-slate-200">
                      {value.prototype_status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-slate-600">{value.role}</p>
                  {value.route && <p className="mt-1 text-[11px] leading-relaxed text-slate-500">{value.route}</p>}
                </div>
              ))}
          </div>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="text-sm font-bold text-slate-900">Regulatory realism and launch gates</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {Object.entries(pitch.regulatory).map(([key, value]) => (
            <div key={key} className="rounded-lg bg-slate-50 p-3">
              <p className="text-[10px] font-bold uppercase tracking-wide text-slate-500">{key.replace(/_/g, " ")}</p>
              <p className="mt-1 text-xs leading-relaxed text-slate-700">{String(value)}</p>
            </div>
          ))}
        </div>
      </Card>

      <Card className="p-5">
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-blue-800" />
          <h2 className="text-sm font-bold text-slate-900">Five-year roadmap with stop/go gates</h2>
        </div>
        <p className="mt-2 text-xs leading-relaxed text-slate-600">{pitch.bfsi_ecosystem_principle}</p>
        <div className="mt-3 grid gap-3 lg:grid-cols-5">
          {pitch.five_year_roadmap.map((stage: any) => (
            <div key={stage.year} className="rounded-xl border border-slate-200 bg-white p-3">
              <p className="text-xs font-bold text-blue-900">{stage.year}</p>
              <p className="mt-2 text-[10px] leading-relaxed text-slate-700">{stage.focus}</p>
              <p className="mt-2 border-t border-slate-100 pt-2 text-[10px] leading-relaxed text-amber-800"><b>Gate:</b> {stage.gate}</p>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <div className="flex items-center gap-2">
            <HandHeart className="h-4 w-4 text-blue-800" />
            <h2 className="text-sm font-bold text-slate-900">Human oversight and AI ethics</h2>
          </div>
          <div className="mt-3 space-y-3">
            {pitch.human_oversight.roles.map((role: string) => <p key={role} className="rounded-lg bg-slate-50 p-3 text-xs leading-relaxed text-slate-700">{role}</p>)}
          </div>
          <p className="mt-3 text-xs font-bold text-slate-900">Human values and misuse controls</p>
          <ul className="mt-2 space-y-2">
            {pitch.human_oversight.interaction_rules.map((rule: string) => <li key={rule} className="flex gap-2 text-xs leading-relaxed text-slate-600"><CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />{rule}</li>)}
          </ul>
          <p className="mt-3 text-xs font-bold text-slate-900">Quality gates</p>
          <ul className="mt-2 space-y-2">
            {pitch.human_oversight.quality_gates.map((gate: string) => <li key={gate} className="flex gap-2 text-xs leading-relaxed text-slate-600"><Shield className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />{gate}</li>)}
          </ul>
        </Card>
        <Card className="p-5">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-blue-800" />
            <h2 className="text-sm font-bold text-slate-900">End-to-end trade-offs: benefits, downsides, controls</h2>
          </div>
          <div className="mt-3 space-y-3">
            {pitch.tradeoffs.map((item: any) => (
              <div key={item.component} className="rounded-lg border border-slate-200 p-3">
                <p className="text-xs font-bold text-slate-900">{item.component}</p>
                <p className="mt-1 text-[10px] leading-relaxed text-emerald-800"><b>Benefit:</b> {item.benefit}</p>
                <p className="mt-1 text-[10px] leading-relaxed text-red-800"><b>Downside:</b> {item.downside}</p>
                <p className="mt-1 text-[10px] leading-relaxed text-slate-600"><b>Control:</b> {item.control}</p>
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="text-sm font-bold text-slate-900">Smallest useful test</h2>
          <p className="mt-1 text-xs text-slate-600">{pilot.duration_days} days · {pilot.participants} participants · {pilot.geography}</p>
          <p className="mt-3 text-xs leading-relaxed text-slate-600">{pilot.recruitment}</p>
          <p className="mt-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-[11px] leading-relaxed text-amber-950">
            <b>Plan B:</b> {pilot.plan_b}
          </p>
          <div className="mt-3 rounded-xl border border-blue-100 bg-blue-50 p-4">
            <p className="text-xs font-bold text-blue-950">{metric.name}</p>
            <p className="mt-1 text-xs leading-relaxed text-slate-700">{metric.definition}</p>
            <p className="mt-2 text-xs font-semibold text-emerald-800">Pass: {metric.pass}</p>
            <p className="mt-1 text-xs font-semibold text-red-800">Kill/redesign: {metric.kill_or_redesign}</p>
          </div>
          <p className="mt-3 text-xs text-slate-600">
            Primary cost estimate: {formatINR(pilot.estimated_budget_inr)}. {pilot.budget_note}
          </p>
          <div className="mt-3 space-y-1.5">
            {Object.entries(pilot.budget_breakdown_inr).map(([name, amount]) => (
              <div key={name} className="flex items-center justify-between gap-3 text-xs">
                <span className="capitalize text-slate-600">{name.replace(/_/g, " ")}</span>
                <span className="font-semibold text-slate-900">{formatINR(Number(amount))}</span>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-700" />
            <h2 className="text-sm font-bold text-slate-900">Risks and dependencies</h2>
          </div>
          <div className="mt-3 space-y-3">
            {pitch.risks_and_controls.map((item: any) => (
              <div key={item.risk} className="rounded-lg bg-slate-50 p-3">
                <p className="text-xs font-bold text-slate-900">{item.risk}</p>
                <p className="mt-1 text-xs leading-relaxed text-slate-600"><b>Control:</b> {item.control}</p>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs font-bold text-slate-700">Must be confirmed before a live launch</p>
          <ul className="mt-2 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-600">
            {pitch.open_dependencies.map((dependency: string) => <li key={dependency}>{dependency}</li>)}
          </ul>
        </Card>
      </div>
    </div>
  );
}
