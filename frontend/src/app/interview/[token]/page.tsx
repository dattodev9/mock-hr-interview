"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  fetchInterviewSession,
  submitCandidateAnswer,
} from "@/lib/api";
import { InterviewSessionResponse } from "@/types";
import {
  CheckCircle2,
  FileAudio,
  PenTool,
  UploadCloud,
  Send,
  Loader2,
  Clock,
  Sparkles,
  AlertCircle,
} from "lucide-react";

export default function CandidateInterviewPage() {
  const params = useParams();
  const token = params.token as string;

  const [session, setSession] = useState<InterviewSessionResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Form input state
  const [inputMode, setInputMode] = useState<"text" | "audio">("text");
  const [textContent, setTextContent] = useState<string>("");
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [audioDuration, setAudioDuration] = useState<number>(0);

  // Instant receipt confirmation toast
  const [receiptNotice, setReceiptNotice] = useState<string | null>(null);

  useEffect(() => {
    loadSession();
  }, [token]);

  async function loadSession() {
    try {
      setLoading(true);
      setError(null);
      const data = await fetchInterviewSession(token);
      setSession(data);
    } catch (err: any) {
      setError(err.message || "Failed to load your interview session.");
    } finally {
      setLoading(false);
    }
  }

  function handleAudioFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setAudioFile(file);

      // Estimate duration or create audio element to read duration
      const audioUrl = URL.createObjectURL(file);
      const audio = new Audio(audioUrl);
      audio.onloadedmetadata = () => {
        setAudioDuration(Math.round(audio.duration) || 60);
      };
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!session?.current_question) return;

    if (inputMode === "text" && !textContent.trim()) {
      alert("Please type your response before submitting.");
      return;
    }

    if (inputMode === "audio" && !audioFile) {
      alert("Please select or upload an audio recording.");
      return;
    }

    try {
      setSubmitting(true);
      setReceiptNotice(null);

      const qId = session.current_question.id;
      const res = await submitCandidateAnswer(token, {
        question_id: qId,
        text_content: inputMode === "text" ? textContent : undefined,
        audio_file: inputMode === "audio" ? audioFile! : undefined,
        duration_seconds: inputMode === "audio" ? audioDuration : Math.max(30, Math.round(textContent.split(" ").length * 0.5)),
      });

      // Immediate confirmation feedback to eliminate candidate anxiety
      setReceiptNotice(`Answer for ${qId} received straight away! Moving to the next question...`);

      // Clear input fields
      setTextContent("");
      setAudioFile(null);
      setAudioDuration(0);

      // Wait 1 second so candidate sees the reassuring receipt confirmation, then refresh session
      setTimeout(async () => {
        await loadSession();
        setReceiptNotice(null);
      }, 1200);
    } catch (err: any) {
      alert(err.message || "Submission failed. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center">
        <Loader2 className="w-10 h-10 text-teal-600 animate-spin mb-4" />
        <p className="text-slate-600 font-medium text-sm">Loading your interview session...</p>
      </div>
    );
  }

  if (error || !session) {
    return (
      <div className="max-w-md mx-auto my-16 bg-white p-8 rounded-2xl border border-red-200 shadow-sm text-center">
        <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
        <h2 className="text-xl font-bold text-slate-900 mb-2">Session Not Found</h2>
        <p className="text-sm text-slate-600 mb-6">{error || "This interview link is invalid or has expired."}</p>
        <p className="text-xs text-slate-500">Please check your invitation email or contact the recruitment team.</p>
      </div>
    );
  }

  // Interview Completed View
  if (session.is_completed || !session.current_question) {
    return (
      <div className="max-w-2xl mx-auto my-16 px-4">
        <div className="bg-white rounded-3xl border border-slate-200 p-10 text-center shadow-sm">
          <div className="w-16 h-16 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center mx-auto mb-6">
            <CheckCircle2 className="w-10 h-10" />
          </div>
          <h1 className="text-3xl font-extrabold text-slate-900 mb-3">All Answers Received!</h1>
          <p className="text-slate-600 text-base mb-6">
            Thank you, <strong>{session.candidate.full_name}</strong>. All 6 of your responses for the{" "}
            <strong>{session.candidate.role_title}</strong> role have been safely saved.
          </p>

          <div className="bg-slate-50 rounded-2xl p-6 text-left border border-slate-200 mb-8 space-y-3">
            <h3 className="font-semibold text-xs text-slate-500 uppercase tracking-wider">Submission Receipt</h3>
            <div className="flex items-center justify-between text-sm py-1 border-b border-slate-200">
              <span className="text-slate-600">Candidate ID</span>
              <span className="font-mono font-medium text-slate-900">{session.candidate.id}</span>
            </div>
            <div className="flex items-center justify-between text-sm py-1 border-b border-slate-200">
              <span className="text-slate-600">Position</span>
              <span className="font-medium text-slate-900">{session.candidate.role_title}</span>
            </div>
            <div className="flex items-center justify-between text-sm py-1">
              <span className="text-slate-600">Answers Logged</span>
              <span className="font-bold text-emerald-600">6 of 6 Complete</span>
            </div>
          </div>

          <p className="text-xs text-slate-500 leading-relaxed">
            Our HR hiring team will review your responses within 48 hours. You do not need to send an email to confirm receipt—your submission is safely on file!
          </p>
        </div>
      </div>
    );
  }

  const currentQ = session.current_question;
  const progressPercent = Math.round(((currentQ.order_index - 1) / currentQ.total_questions) * 100);

  return (
    <div className="max-w-3xl mx-auto px-4 py-10">
      {/* Top Header Card */}
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm mb-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
              {session.candidate.role_title}
            </span>
            <h1 className="text-xl font-bold text-slate-900 mt-2">
              Welcome, {session.candidate.full_name}
            </h1>
          </div>
          <div className="text-right">
            <div className="text-sm font-semibold text-slate-900">
              Question {currentQ.order_index} of {currentQ.total_questions}
            </div>
            <div className="text-xs text-slate-500 mt-0.5">
              {session.answered_question_ids.length} answered so far
            </div>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="mt-5">
          <div className="h-2 w-full bg-slate-100 rounded-full overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-teal-500 to-emerald-500 transition-all duration-500"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      </div>

      {/* Instant Confirmation Toast */}
      {receiptNotice && (
        <div className="mb-6 p-4 rounded-xl bg-emerald-50 border border-emerald-300 text-emerald-800 flex items-center gap-3 animate-fade-in shadow-sm">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
          <span className="text-sm font-medium">{receiptNotice}</span>
        </div>
      )}

      {/* Main Question Card */}
      <div className="bg-white rounded-3xl border border-slate-200 shadow-sm p-8">
        <div className="mb-6">
          <div className="text-xs font-bold text-teal-600 tracking-wider uppercase mb-2">
            Question {currentQ.order_index}
          </div>
          <h2 className="text-2xl font-bold text-slate-900 leading-snug">
            {currentQ.prompt}
          </h2>
        </div>

        {/* Modality Switcher (Typed Text vs Audio Upload) */}
        <div className="flex border-b border-slate-200 mb-6">
          <button
            type="button"
            onClick={() => setInputMode("text")}
            className={`flex items-center gap-2 pb-3 px-4 text-sm font-medium border-b-2 transition-colors ${
              inputMode === "text"
                ? "border-teal-600 text-teal-700 font-semibold"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            <PenTool className="w-4 h-4" />
            <span>Type Your Answer</span>
          </button>
          <button
            type="button"
            onClick={() => setInputMode("audio")}
            className={`flex items-center gap-2 pb-3 px-4 text-sm font-medium border-b-2 transition-colors ${
              inputMode === "audio"
                ? "border-teal-600 text-teal-700 font-semibold"
                : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
          >
            <FileAudio className="w-4 h-4" />
            <span>Upload Audio File</span>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          {inputMode === "text" ? (
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
                Your Answer (Text)
              </label>
              <textarea
                value={textContent}
                onChange={(e) => setTextContent(e.target.value)}
                placeholder="Describe your experience in detail. Include specific results, actions, and reflections..."
                rows={7}
                className="w-full rounded-xl border border-slate-300 p-4 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:border-transparent transition-all placeholder:text-slate-400"
              />
              <div className="flex justify-between text-xs text-slate-400 mt-2">
                <span>Tip: A structured answer citing concrete results provides the best signal.</span>
                <span>{textContent.split(/\s+/).filter(Boolean).length} words</span>
              </div>
            </div>
          ) : (
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-2">
                Upload Recorded Audio (.m4a, .mp3, .wav)
              </label>
              <div className="border-2 border-dashed border-slate-300 rounded-2xl p-8 text-center hover:border-teal-500 transition-colors bg-slate-50">
                <input
                  type="file"
                  id="audio-upload"
                  accept="audio/*,.m4a,.mp3,.wav,.ogg"
                  onChange={handleAudioFileChange}
                  className="hidden"
                />
                <label
                  htmlFor="audio-upload"
                  className="cursor-pointer flex flex-col items-center justify-center"
                >
                  <UploadCloud className="w-12 h-12 text-slate-400 mb-3 hover:text-teal-600 transition-colors" />
                  <span className="text-sm font-medium text-slate-800">
                    {audioFile ? audioFile.name : "Click to select or drag and drop your audio file"}
                  </span>
                  <span className="text-xs text-slate-500 mt-1">
                    Accepts .m4a, .mp3, .wav (up to 25MB)
                  </span>
                </label>
              </div>

              {audioFile && (
                <div className="mt-4 p-3 bg-teal-50 border border-teal-200 rounded-xl flex items-center justify-between text-xs text-teal-800">
                  <div className="flex items-center gap-2">
                    <FileAudio className="w-4 h-4 text-teal-600" />
                    <span className="font-medium">{audioFile.name}</span>
                    <span className="text-slate-500">({(audioFile.size / 1024 / 1024).toFixed(2)} MB)</span>
                  </div>
                  {audioDuration > 0 && (
                    <div className="flex items-center gap-1 font-mono text-teal-700">
                      <Clock className="w-3.5 h-3.5" />
                      <span>{audioDuration}s</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Submit Button */}
          <div className="pt-4 border-t border-slate-100 flex items-center justify-between">
            <span className="text-xs text-slate-500">
              Reloading the page preserves your completed questions.
            </span>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-teal-600 text-white font-semibold hover:bg-teal-700 disabled:opacity-50 transition-colors shadow-sm"
            >
              {submitting ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>Submitting & Confirming...</span>
                </>
              ) : (
                <>
                  <span>Submit Answer</span>
                  <Send className="w-4 h-4" />
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
