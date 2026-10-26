export interface CandidatePublicInfo {
  id: string;
  full_name: string;
  role_title: string;
}

export interface QuestionPublicInfo {
  id: string;
  order_index: number;
  total_questions: number;
  prompt: string;
}

export interface InterviewSessionResponse {
  candidate: CandidatePublicInfo;
  current_question: QuestionPublicInfo | null;
  answered_question_ids: string[];
  is_completed: boolean;
}

export interface SubmissionAckResponse {
  status: string;
  message: string;
  question_id: string;
  next_question_id: string | null;
  is_completed: boolean;
}

export interface RoleSummaryResponse {
  id: string;
  slug: string;
  title: string;
  department: string;
  total_candidates: number;
  pending_scoring: number;
  completed_scoring: number;
}

export interface CandidateSummaryItem {
  id: string;
  full_name: string;
  email: string;
  role_id: string;
  role_title: string;
  status: string;
  progress: string;
  average_score: number | null;
  has_overrides: boolean;
  job_status_summary: {
    scored: number;
    queued: number;
    failed: number;
    needs_a_person: number;
  };
  submitted_at: string | null;
}

export interface ScoringJobInfo {
  id: string;
  status: "queued" | "scored" | "failed" | "needs_a_person";
  suggested_score: number | null;
  suggested_reason: string | null;
  error_message: string | null;
  retry_count: number;
}

export interface OverrideInfo {
  id: string;
  hr_email: string;
  original_score: number | null;
  override_score: number;
  reason: string;
  overridden_at: string;
}

export interface AnswerDetailItem {
  answer_id: string;
  question_id: string;
  question_prompt: string;
  input_type: "text" | "audio";
  text_content: string | null;
  audio_url: string | null;
  duration_seconds: number;
  version: number;
  scoring_job: ScoringJobInfo | null;
  effective_score: number | null;
  override: OverrideInfo | null;
}

export interface CandidateDetailResponse {
  id: string;
  full_name: string;
  email: string;
  role_id: string;
  role_title: string;
  status: string;
  average_score: number | null;
  answers: AnswerDetailItem[];
}
