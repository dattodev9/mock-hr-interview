"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  fetchHRCandidateDetail,
  overrideAnswerScore,
  retryScoringJob,
  API_BASE_URL,
} from "@/lib/api";
import { CandidateDetailResponse, AnswerDetailItem } from "@/types";
import {
  ArrowLeft,
  CheckCircle,
  Clock,
  AlertTriangle,
  HelpCircle,
  FileAudio,
  PenTool,
  RotateCcw,
  Edit3,
  X,
  Sparkles,
  ShieldAlert,
  Loader2,
  CheckCircle2,
} from "lucide-react";

export default function CandidateDetailPage() {
  const params = useParams();
  const candidateId = params.id as string;

  const [candidate, setCandidate] = useState<CandidateDetailResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Override modal state
  const [activeAnswerForOverride, setActiveAnswerForOverride] = useState<AnswerDetailItem | null>(null);
  const [overrideScore, setOverrideScore] = useState<number>(3);
  const [overrideReason, setOverrideReason] = useState<string>("");
  const [overrideSubmitting, setOverrideSubmitting] = useState<boolean>(false);
  const [overrideError, setOverrideError] = useState<string | null>(null);

  // Retry job loading map
  const [retryingJobIds, setRetryingJobIds] = useState<{ [key: string]: boolean }>({});

  useEffect(() => {
    loadCandidate();
  }, [candidateId]);

  async function loadCandidate() {
    try {
      setLoading(true);
      setError(null);
      const data = await fetchHRCandidateDetail(candidateId);
      setCandidate(data);
    } catch (err: any) {
      setError(err.message || "Failed to load candidate details.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRetryJob(jobId: string, answerId: string) {
    try {
      setRetryingJobIds((prev) => ({ ...prev, [jobId]: true }));
      await retryScoringJob(jobId);
      await loadCandidate();
    } catch (err: any) {
      alert(err.message || "Retry request failed.");
    } finally {
      setRetryingJobIds((prev) => ({ ...prev, [jobId]: false }));
    }
  }

  function openOverrideModal(ans: AnswerDetailItem) {
    setActiveAnswerForOverride(ans);
    setOverrideScore(ans.effective_score || 3);
    setOverrideReason(ans.override?.reason || "");
    setOverrideError(null);
  }

  async function handleSaveOverride(e: React.FormEvent) {
    e.preventDefault();
    if (!activeAnswerForOverride) return;

    if (overrideReason.trim().length < 10) {
      setOverrideError("HR must provide a justification of at least 10 characters.");
      return;
    }

    try {
      setOverrideSubmitting(true);
      setOverrideError(null);
      await overrideAnswerScore(
        activeAnswerForOverride.answer_id,
        {
          override_score: overrideScore,
          reason: overrideReason.trim(),
        },
        "lan.pham@mockhr.ai"
      );

      setActiveAnswerForOverride(null);
      await loadCandidate();
    } catch (err: any) {
      setOverrideError(err.message || "Failed to save score override.");
    } finally {
      setOverrideSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center">
        <Loader2 className="w-10 h-10 text-teal-600 animate-spin mb-4" />
        <p className="text-slate-600 font-medium text-sm">Loading candidate evaluation record...</p>
      </div>
    );
  }

  if (error || !candidate) {
    return (
      <div className="max-w-md mx-auto my-16 bg-white p-8 rounded-2xl border border-red-200 shadow-sm text-center">
        <AlertTriangle className="w-12 h-12 text-red-500 mx-auto mb-4" />
        <h2 className="text-xl font-bold text-slate-900 mb-2">Candidate Not Found</h2>
        <p className="text-sm text-slate-600 mb-6">{error || "Could not retrieve candidate record."}</p>
        <Link
          href="/hr"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-semibold"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to HR Cockpit</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
      {/* Navigation Breadcrumb */}
      <div className="mb-6">
        <Link
          href="/hr"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Candidate List</span>
        </Link>
      </div>

      {/* Candidate Profile Header Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-8 shadow-sm mb-8 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">{candidate.full_name}</h1>
            <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
              {candidate.id}
            </span>
          </div>
          <div className="text-sm text-slate-500 mt-1 flex flex-wrap items-center gap-x-4 gap-y-1">
            <span>Role: <strong className="text-slate-800 font-medium">{candidate.role_title}</strong></span>
            <span>•</span>
            <span>Email: <span className="text-slate-800">{candidate.email}</span></span>
            <span>•</span>
            <span>Status: <span className="font-semibold text-slate-800 capitalize">{candidate.status.replace("_", " ")}</span></span>
          </div>
        </div>

        <div className="flex items-center gap-4 bg-slate-50 border border-slate-200 p-4 rounded-xl self-start md:self-auto">
          <div className="text-right">
            <div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">Composite Score</div>
            <div className="text-2xl font-black text-slate-900">
              {candidate.average_score !== null ? candidate.average_score.toFixed(1) : "—"}
              <span className="text-xs text-slate-400 font-normal"> / 4.0</span>
            </div>
          </div>
          <div className="w-10 h-10 rounded-full bg-teal-100 text-teal-700 flex items-center justify-center font-bold text-sm">
            {candidate.average_score && candidate.average_score >= 3.0 ? "PASS" : "REV"}
          </div>
        </div>
      </div>

      {/* Answers Section */}
      <div className="space-y-6">
        <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
          <span>Interview Answers</span>
          <span className="text-xs font-medium text-slate-500">({candidate.answers.length} submitted)</span>
        </h2>

        {candidate.answers.map((ans, idx) => {
          const job = ans.scoring_job;
          const isScored = job?.status === "scored";
          const isFailed = job?.status === "failed";
          const isReview = job?.status === "needs_a_person";
          const isQueued = job?.status === "queued";

          return (
            <div
              key={ans.answer_id}
              className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden"
            >
              {/* Question Header Bar */}
              <div className="bg-slate-50 border-b border-slate-200 px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <span className="w-7 h-7 rounded-lg bg-slate-900 text-white font-bold text-xs flex items-center justify-center shrink-0">
                    {ans.question_id}
                  </span>
                  <span className="font-semibold text-slate-900 text-sm">{ans.question_prompt}</span>
                </div>

                <div className="flex items-center gap-2">
                  {/* Status Badge */}
                  {isScored && (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                      <CheckCircle className="w-3.5 h-3.5" />
                      Scored
                    </span>
                  )}
                  {isQueued && (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-full bg-blue-100 text-blue-800">
                      <Clock className="w-3.5 h-3.5" />
                      Queued
                    </span>
                  )}
                  {isFailed && (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-full bg-red-100 text-red-800">
                      <AlertTriangle className="w-3.5 h-3.5" />
                      Failed
                    </span>
                  )}
                  {isReview && (
                    <span className="inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800">
                      <HelpCircle className="w-3.5 h-3.5" />
                      Needs Review
                    </span>
                  )}

                  {/* Version tag if answer was resubmitted */}
                  {ans.version > 1 && (
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-200 text-slate-700">
                      v{ans.version} (Updated)
                    </span>
                  )}
                </div>
              </div>

              {/* Answer Content Body */}
              <div className="p-6">
                <div className="mb-4">
                  <div className="text-xs uppercase tracking-wider text-slate-400 font-semibold mb-2 flex items-center gap-1.5">
                    {ans.input_type === "audio" ? (
                      <>
                        <FileAudio className="w-3.5 h-3.5 text-teal-600" />
                        <span>Audio Recording ({ans.duration_seconds}s)</span>
                      </>
                    ) : (
                      <>
                        <PenTool className="w-3.5 h-3.5 text-slate-600" />
                        <span>Candidate Transcript ({ans.duration_seconds}s duration)</span>
                      </>
                    )}
                  </div>

                  {/* Audio Player if recording attached */}
                  {ans.audio_url && (
                    <div className="mb-4 p-4 bg-slate-50 border border-slate-200 rounded-xl">
                      <audio controls className="w-full h-10">
                        <source src={`${API_BASE_URL}${ans.audio_url}`} />
                        Your browser does not support audio playback.
                      </audio>
                    </div>
                  )}

                  {/* Transcript Content */}
                  {ans.text_content ? (
                    <p className="text-sm text-slate-800 bg-slate-50/60 p-4 rounded-xl border border-slate-100 leading-relaxed italic">
                      "{ans.text_content}"
                    </p>
                  ) : (
                    <p className="text-xs text-slate-400 italic">No text transcript provided (Audio recording file only).</p>
                  )}
                </div>

                {/* AI Scoring & Evaluation Card */}
                <div className="mt-6 border-t border-slate-100 pt-5">
                  <div className="bg-gradient-to-r from-teal-50/50 to-emerald-50/50 border border-teal-100 rounded-xl p-5">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-3">
                      <div className="flex items-center gap-2">
                        <Sparkles className="w-4 h-4 text-teal-600" />
                        <span className="text-xs font-bold text-teal-900 uppercase tracking-wider">
                          AI Suggested Score & Reasoning
                        </span>
                      </div>

                      <div className="flex items-center gap-3">
                        {/* Score Display */}
                        {ans.effective_score !== null ? (
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-slate-500 font-medium">Active Score:</span>
                            <span className="text-lg font-extrabold px-3 py-1 rounded-lg bg-teal-600 text-white shadow-sm">
                              {ans.effective_score} / 4
                            </span>
                          </div>
                        ) : (
                          <span className="text-xs text-slate-400 font-medium">No score yet</span>
                        )}

                        {/* Override Action */}
                        <button
                          type="button"
                          onClick={() => openOverrideModal(ans)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm"
                        >
                          <Edit3 className="w-3.5 h-3.5 text-slate-500" />
                          <span>{ans.override ? "Edit Override" : "Override"}</span>
                        </button>
                      </div>
                    </div>

                    {/* AI Rationale Text */}
                    {job?.suggested_reason ? (
                      <p className="text-xs text-slate-700 leading-relaxed font-sans">
                        <strong>Rubric Rationale:</strong> {job.suggested_reason}
                      </p>
                    ) : job?.error_message ? (
                      <div className="text-xs text-red-700 flex items-center justify-between">
                        <span><strong>Job Issue:</strong> {job.error_message}</span>
                        {isFailed && (
                          <button
                            type="button"
                            onClick={() => handleRetryJob(job.id, ans.answer_id)}
                            disabled={retryingJobIds[job.id]}
                            className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-red-600 text-white font-semibold text-xs hover:bg-red-700"
                          >
                            <RotateCcw className={`w-3.5 h-3.5 ${retryingJobIds[job.id] ? "animate-spin" : ""}`} />
                            <span>Retry Scoring</span>
                          </button>
                        )}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-400">Scoring job in progress...</p>
                    )}

                    {/* HR Override Audit Card if present */}
                    {ans.override && (
                      <div className="mt-3 pt-3 border-t border-teal-200/60 bg-white/70 p-3 rounded-lg border text-xs">
                        <div className="flex items-center justify-between font-semibold text-amber-900 mb-1">
                          <span className="flex items-center gap-1.5">
                            <ShieldAlert className="w-3.5 h-3.5 text-amber-600" />
                            Overridden by {ans.override.hr_email} (Score {ans.override.override_score})
                          </span>
                          <span className="text-[11px] text-slate-400 font-normal">
                            Original AI: {ans.override.original_score || "N/A"}
                          </span>
                        </div>
                        <p className="text-slate-700 italic">
                          "{ans.override.reason}"
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Score Override Modal */}
      {activeAnswerForOverride && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-lg w-full p-6 animate-scale-up">
            <div className="flex items-center justify-between pb-4 border-b border-slate-100 mb-4">
              <h3 className="font-bold text-lg text-slate-900">
                Override Score: Question {activeAnswerForOverride.question_id}
              </h3>
              <button
                type="button"
                onClick={() => setActiveAnswerForOverride(null)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveOverride} className="space-y-5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
                  Select New Score (1 to 4)
                </label>
                <div className="grid grid-cols-4 gap-3">
                  {[1, 2, 3, 4].map((s) => (
                    <button
                      type="button"
                      key={s}
                      onClick={() => setOverrideScore(s)}
                      className={`py-3 rounded-xl font-bold text-base border transition-all ${
                        overrideScore === s
                          ? "bg-teal-600 text-white border-teal-600 shadow-sm"
                          : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
                      }`}
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
                  Mandatory Justification Reason (Minimum 10 Characters)
                </label>
                <textarea
                  rows={4}
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="Explain why you are adjusting this score (e.g., candidate communicated key impact metrics verbally)..."
                  className="w-full rounded-xl border border-slate-300 p-3 text-sm focus:outline-none focus:ring-2 focus:ring-teal-500 placeholder:text-slate-400"
                />
                <div className="flex justify-between text-xs mt-1 text-slate-500">
                  <span>Enforces audit accountability for human judgment.</span>
                  <span className={overrideReason.trim().length < 10 ? "text-red-500 font-semibold" : "text-emerald-600"}>
                    {overrideReason.trim().length} / 10 min chars
                  </span>
                </div>
              </div>

              {overrideError && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-xl text-xs text-red-700">
                  {overrideError}
                </div>
              )}

              <div className="pt-4 border-t border-slate-100 flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setActiveAnswerForOverride(null)}
                  className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={overrideSubmitting || overrideReason.trim().length < 10}
                  className="px-5 py-2.5 rounded-xl bg-teal-600 text-white text-xs font-semibold hover:bg-teal-700 disabled:opacity-40 transition-colors shadow-sm"
                >
                  {overrideSubmitting ? "Saving Override..." : "Save Override"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
