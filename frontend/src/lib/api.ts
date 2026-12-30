import {
  InterviewSessionResponse,
  SubmissionAckResponse,
  RoleSummaryResponse,
  CandidateSummaryItem,
  CandidateDetailResponse,
} from "@/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Candidate Portal API
export async function fetchInterviewSession(token: string): Promise<InterviewSessionResponse> {
  const res = await fetch(`${API_BASE_URL}/api/v1/interview/${token}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`Failed to load interview session: ${res.statusText}`);
  }
  return res.json();
}

export async function submitCandidateAnswer(
  token: string,
  data: {
    question_id: string;
    text_content?: string;
    duration_seconds?: number;
    audio_file?: File;
  }
): Promise<SubmissionAckResponse> {
  if (data.audio_file) {
    const formData = new FormData();
    formData.append("question_id", data.question_id);
    formData.append("duration_seconds", String(data.duration_seconds || 0));
    formData.append("audio_file", data.audio_file);

    const res = await fetch(`${API_BASE_URL}/api/v1/interview/${token}/answers`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      throw new Error(`Submission failed: ${res.statusText}`);
    }
    return res.json();
  } else {
    const res = await fetch(`${API_BASE_URL}/api/v1/interview/${token}/answers`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question_id: data.question_id,
        text_content: data.text_content,
        duration_seconds: data.duration_seconds || 0,
      }),
    });
    if (!res.ok) {
      throw new Error(`Submission failed: ${res.statusText}`);
    }
    return res.json();
  }
}

// HR Administration API
const HR_TOKEN_KEY = "hr_token";
const HR_DEMO_KEY = "hr_demo";

export function isHRDemo(): boolean {
  return typeof window !== "undefined" && sessionStorage.getItem(HR_DEMO_KEY) === "1";
}

export function getHRToken(): string | null {
  return typeof window === "undefined" ? null : sessionStorage.getItem(HR_TOKEN_KEY);
}

export function logoutHR() {
  sessionStorage.removeItem(HR_TOKEN_KEY);
  sessionStorage.removeItem(HR_DEMO_KEY);
  window.dispatchEvent(new Event("hr-logout"));
}

export async function loginHR(email: string, password: string) {
  const res = await fetch(`${API_BASE_URL}/api/v1/hr/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(typeof errorData.detail === "string" ? errorData.detail : "Sign-in failed.");
  }
  const data: { token: string; email: string } = await res.json();
  sessionStorage.removeItem(HR_DEMO_KEY);
  sessionStorage.setItem(HR_TOKEN_KEY, data.token);
}

export async function loginHRDemo() {
  const res = await fetch(`${API_BASE_URL}/api/v1/hr/demo-login`, { method: "POST" });
  if (!res.ok) {
    throw new Error("The demo view is not available.");
  }
  const data: { token: string } = await res.json();
  sessionStorage.setItem(HR_DEMO_KEY, "1");
  sessionStorage.setItem(HR_TOKEN_KEY, data.token);
}

async function hrFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${getHRToken() ?? ""}`);
  const res = await fetch(`${API_BASE_URL}${path}`, { ...init, headers, cache: "no-store" });
  if (res.status === 401) logoutHR();
  return res;
}

export async function fetchHRAudio(audioPath: string): Promise<Blob> {
  const res = await hrFetch(audioPath);
  if (!res.ok) {
    throw new Error(`Failed to load recording: ${res.statusText}`);
  }
  return res.blob();
}

export async function fetchHRRoles(): Promise<RoleSummaryResponse[]> {
  const res = await hrFetch("/api/v1/hr/roles");
  if (!res.ok) {
    throw new Error(`Failed to load roles: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchHRCandidates(
  roleId?: string,
  statusFilter?: string
): Promise<CandidateSummaryItem[]> {
  const params = new URLSearchParams();
  if (roleId) params.append("role_id", roleId);
  if (statusFilter) params.append("status_filter", statusFilter);

  const res = await hrFetch(`/api/v1/hr/candidates?${params.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to load candidates: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchHRCandidateDetail(candidateId: string): Promise<CandidateDetailResponse> {
  const res = await hrFetch(`/api/v1/hr/candidates/${candidateId}`);
  if (!res.ok) {
    throw new Error(`Failed to load candidate details: ${res.statusText}`);
  }
  return res.json();
}

export async function overrideAnswerScore(
  answerId: string,
  payload: { override_score: number; reason: string }
) {
  const res = await hrFetch(`/api/v1/hr/answers/${answerId}/override`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({}));
    throw new Error(errorData.detail || `Override failed: ${res.statusText}`);
  }
  return res.json();
}

export async function retryScoringJob(jobId: string) {
  const res = await hrFetch(`/api/v1/hr/scoring-jobs/${jobId}/retry`, { method: "POST" });
  if (!res.ok) {
    throw new Error(`Retry failed: ${res.statusText}`);
  }
  return res.json();
}

export { API_BASE_URL };
