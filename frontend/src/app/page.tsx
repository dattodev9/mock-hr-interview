import Link from "next/link";
import { UserCheck, ShieldCheck, ArrowRight, CheckCircle2, Sparkles } from "lucide-react";

export default function HomePage() {
  return (
    <div className="max-w-5xl mx-auto px-4 py-12 sm:px-6 lg:px-8">
      <div className="text-center max-w-3xl mx-auto mb-12">
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 mb-4">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Demo Project</span>
        </div>
        <h1 className="text-4xl font-extrabold text-slate-900 tracking-tight sm:text-5xl">
          MockHR Internal Hiring Portal
        </h1>
        <p className="mt-4 text-lg text-slate-600">
          <strong>The system suggests. HR decides.</strong> Eliminating scoring backlogs, reducing candidate anxiety, and maintaining calibrated evaluation standards.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-12">
        {/* Candidate Experience Card */}
        <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between">
          <div>
            <div className="w-12 h-12 rounded-xl bg-teal-50 border border-teal-100 flex items-center justify-center text-teal-600 mb-6">
              <UserCheck className="w-6 h-6" />
            </div>
            <h2 className="text-2xl font-bold text-slate-900 mb-3">Candidate Area</h2>
            <p className="text-slate-600 text-sm mb-6 leading-relaxed">
              Open personal interview links with no password. Answer sequential questions with typed text or audio file uploads, receive instantaneous submission confirmations, and safely resume after reloads.
            </p>
            <div className="space-y-2 mb-6">
              <div className="flex items-center text-xs text-slate-600 gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-500" />
                <span>Passwordless direct access token</span>
              </div>
              <div className="flex items-center text-xs text-slate-600 gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-500" />
                <span>Immediate answer receipt acknowledgment</span>
              </div>
              <div className="flex items-center text-xs text-slate-600 gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-500" />
                <span>Zero score leaks (Candidate never sees grades)</span>
              </div>
            </div>
          </div>
          <div className="pt-4 border-t border-slate-100">
            <Link
              href="/interview/tok_c2041"
              className="inline-flex items-center justify-center w-full px-4 py-2.5 rounded-xl bg-teal-600 text-white font-medium hover:bg-teal-700 transition-colors gap-2"
            >
              <span>Launch Candidate Demo (`tok_c2041`)</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>

        {/* HR Cockpit Card */}
        <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between">
          <div>
            <div className="w-12 h-12 rounded-xl bg-indigo-50 border border-indigo-100 flex items-center justify-center text-indigo-600 mb-6">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <h2 className="text-2xl font-bold text-slate-900 mb-3">HR Cockpit</h2>
            <p className="text-slate-600 text-sm mb-6 leading-relaxed">
              Internal review dashboard across 5 open roles. Inspect candidate submissions, AI-suggested scores (1–4), and rubric rationales. Override scores with mandatory justification and retry failed jobs.
            </p>
            <div className="space-y-2 mb-6">
              <div className="flex items-center text-xs text-slate-600 gap-2">
                <CheckCircle2 className="w-4 h-4 text-indigo-500" />
                <span>Labeled mock authentication selector</span>
              </div>
              <div className="flex items-center text-xs text-slate-600 gap-2">
                <CheckCircle2 className="w-4 h-4 text-indigo-500" />
                <span>Transparent scoring status badges</span>
              </div>
              <div className="flex items-center text-xs text-slate-600 gap-2">
                <CheckCircle2 className="w-4 h-4 text-indigo-500" />
                <span>Audited human override mechanism</span>
              </div>
            </div>
          </div>
          <div className="pt-4 border-t border-slate-100">
            <Link
              href="/hr"
              className="inline-flex items-center justify-center w-full px-4 py-2.5 rounded-xl bg-indigo-600 text-white font-medium hover:bg-indigo-700 transition-colors gap-2"
            >
              <span>Open HR Evaluation Dashboard</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </div>

      {/* Key Invariants & Red Flag Checklist */}
      <div className="bg-slate-100 rounded-xl p-6 border border-slate-200">
        <h3 className="font-semibold text-slate-900 text-sm mb-3">Compliance & Invariants Checklist</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-slate-600">
          <div className="bg-white p-3 rounded-lg border border-slate-200 flex items-start gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span><strong>Deduplication:</strong> Submitting twice updates the answer without duplicate scores.</span>
          </div>
          <div className="bg-white p-3 rounded-lg border border-slate-200 flex items-start gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span><strong>Security Isolation:</strong> Candidate API never exposes grades, rubrics, or other candidates.</span>
          </div>
          <div className="bg-white p-3 rounded-lg border border-slate-200 flex items-start gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span><strong>Prompt Injection Neutralized:</strong> Delimited XML defense protects rubric scoring.</span>
          </div>
          <div className="bg-white p-3 rounded-lg border border-slate-200 flex items-start gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span><strong>Failure Transparency:</strong> Failed jobs show a retry button, never defaulting to score 1.</span>
          </div>
        </div>
      </div>
    </div>
  );
}
