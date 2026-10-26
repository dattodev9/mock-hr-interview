"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  fetchHRRoles,
  fetchHRCandidates,
} from "@/lib/api";
import { RoleSummaryResponse, CandidateSummaryItem } from "@/types";
import {
  Users,
  Search,
  Filter,
  CheckCircle,
  Clock,
  AlertTriangle,
  HelpCircle,
  ArrowRight,
  ShieldAlert,
  Loader2,
  RefreshCw,
  ExternalLink,
} from "lucide-react";

export default function HRDashboardPage() {
  const [roles, setRoles] = useState<RoleSummaryResponse[]>([]);
  const [selectedRoleId, setSelectedRoleId] = useState<string>("");
  const [candidates, setCandidates] = useState<CandidateSummaryItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  // Mocked HR Session state
  const [activeHRUser, setActiveHRUser] = useState<string>("lan.pham@mockhr.ai");

  useEffect(() => {
    loadInitialData();
  }, []);

  useEffect(() => {
    if (selectedRoleId) {
      loadCandidates(selectedRoleId);
    }
  }, [selectedRoleId, statusFilter]);

  async function loadInitialData() {
    try {
      setLoading(true);
      const roleList = await fetchHRRoles();
      setRoles(roleList);
      if (roleList.length > 0) {
        setSelectedRoleId(roleList[0].id);
      }
    } catch (err) {
      console.error("Failed to load HR roles:", err);
    } finally {
      setLoading(false);
    }
  }

  async function loadCandidates(roleId: string) {
    try {
      setRefreshing(true);
      const data = await fetchHRCandidates(
        roleId,
        statusFilter === "all" ? undefined : statusFilter
      );
      setCandidates(data);
    } catch (err) {
      console.error("Failed to load candidates:", err);
    } finally {
      setRefreshing(false);
    }
  }

  const filteredCandidates = candidates.filter((c) => {
    const matchesSearch =
      c.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      c.email.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesSearch;
  });

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
      {/* Mock Authentication Notice Banner */}
      <div className="mb-6 bg-amber-50 border border-amber-200 rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-amber-800">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0" />
          <span>
            <strong>[Mock Authentication Active]:</strong> Signed in as{" "}
            <span className="font-mono font-semibold">{activeHRUser}</span> (HR Talent Lead).
          </span>
        </div>
        <div className="flex items-center gap-2">
          <label htmlFor="hr-user-select" className="text-slate-600">Switch Scorer:</label>
          <select
            id="hr-user-select"
            value={activeHRUser}
            onChange={(e) => setActiveHRUser(e.target.value)}
            className="rounded border border-amber-300 bg-white py-1 px-2 text-xs font-medium text-slate-800 focus:outline-none"
          >
            <option value="lan.pham@mockhr.ai">Lan Pham (Scorer 1)</option>
            <option value="minh.tran@mockhr.ai">Minh Tran (Scorer 2)</option>
            <option value="lead@mockhr.ai">Lead (Reference Reviewer)</option>
          </select>
        </div>
      </div>

      {/* Page Title & Stats */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-3xl font-extrabold text-slate-900 tracking-tight">
            HR Hiring Evaluation Cockpit
          </h1>
          <p className="text-sm text-slate-600 mt-1">
            Human-in-the-loop decision cockpit. The system suggests scores; HR retains authoritative judgment.
          </p>
        </div>

        <button
          onClick={() => selectedRoleId && loadCandidates(selectedRoleId)}
          disabled={refreshing}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50 transition-colors shadow-sm self-start md:self-auto"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin text-teal-600" : ""}`} />
          <span>Refresh Data</span>
        </button>
      </div>

      {/* Role Navigation Tabs */}
      <div className="border-b border-slate-200 mb-6 flex overflow-x-auto gap-2 pb-1">
        {roles.map((r) => {
          const isSelected = r.id === selectedRoleId;
          return (
            <button
              key={r.id}
              onClick={() => setSelectedRoleId(r.id)}
              className={`flex items-center gap-2 py-3 px-4 rounded-xl text-sm font-semibold transition-all whitespace-nowrap ${
                isSelected
                  ? "bg-slate-900 text-white shadow-sm"
                  : "bg-white text-slate-600 hover:bg-slate-100 border border-slate-200"
              }`}
            >
              <span>{r.title}</span>
              <span
                className={`text-xs px-2 py-0.5 rounded-full ${
                  isSelected ? "bg-slate-700 text-slate-200" : "bg-slate-100 text-slate-600"
                }`}
              >
                {r.total_candidates}
              </span>
            </button>
          );
        })}
      </div>

      {/* Filter & Search Bar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm mb-6 flex flex-col sm:flex-row gap-4 items-center justify-between">
        <div className="relative w-full sm:w-96">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search candidate name, ID, or email..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2 text-sm rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:border-transparent"
          />
        </div>

        <div className="flex items-center gap-3 w-full sm:w-auto">
          <Filter className="w-4 h-4 text-slate-500" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white py-2 px-3 text-sm font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500"
          >
            <option value="all">All Outcomes</option>
            <option value="awaiting_decision">Awaiting Decision</option>
            <option value="advanced">Advanced</option>
            <option value="rejected">Rejected</option>
            <option value="withdrew">Withdrew</option>
          </select>
        </div>
      </div>

      {/* Candidates Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-20 text-center">
            <Loader2 className="w-8 h-8 text-teal-600 animate-spin mx-auto mb-3" />
            <p className="text-sm text-slate-500">Loading candidates for role...</p>
          </div>
        ) : filteredCandidates.length === 0 ? (
          <div className="py-20 text-center text-slate-500">
            <Users className="w-12 h-12 text-slate-300 mx-auto mb-3" />
            <p className="text-base font-semibold text-slate-700">No candidates found</p>
            <p className="text-xs text-slate-400 mt-1">Try adjusting your search query or status filter.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm text-slate-700">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                <tr>
                  <th className="py-3.5 px-6">Candidate</th>
                  <th className="py-3.5 px-4">Progress</th>
                  <th className="py-3.5 px-4">Job Statuses</th>
                  <th className="py-3.5 px-4 text-center">Average Score</th>
                  <th className="py-3.5 px-4">Pipeline Outcome</th>
                  <th className="py-3.5 px-6 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredCandidates.map((cand) => (
                  <tr key={cand.id} className="hover:bg-slate-50/70 transition-colors">
                    <td className="py-4 px-6">
                      <div className="font-semibold text-slate-900">{cand.full_name}</div>
                      <div className="text-xs text-slate-500 flex items-center gap-2 mt-0.5">
                        <span className="font-mono bg-slate-100 px-1.5 py-0.5 rounded text-slate-700">
                          {cand.id}
                        </span>
                        <span>{cand.email}</span>
                      </div>
                    </td>

                    <td className="py-4 px-4 font-mono text-xs">
                      <span className="font-semibold text-slate-800">{cand.progress}</span>
                    </td>

                    <td className="py-4 px-4">
                      <div className="flex items-center gap-1.5">
                        {cand.job_status_summary.scored > 0 && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <CheckCircle className="w-3 h-3" />
                            {cand.job_status_summary.scored} scored
                          </span>
                        )}
                        {cand.job_status_summary.queued > 0 && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200">
                            <Clock className="w-3 h-3" />
                            {cand.job_status_summary.queued} queued
                          </span>
                        )}
                        {cand.job_status_summary.failed > 0 && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full bg-red-50 text-red-700 border border-red-200">
                            <AlertTriangle className="w-3 h-3" />
                            {cand.job_status_summary.failed} failed
                          </span>
                        )}
                        {cand.job_status_summary.needs_a_person > 0 && (
                          <span className="inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200">
                            <HelpCircle className="w-3 h-3" />
                            {cand.job_status_summary.needs_a_person} review
                          </span>
                        )}
                      </div>
                    </td>

                    <td className="py-4 px-4 text-center">
                      {cand.average_score !== null ? (
                        <div className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg font-bold text-sm bg-slate-100 text-slate-900 border border-slate-200">
                          <span>{cand.average_score.toFixed(1)}</span>
                          <span className="text-xs text-slate-400 font-normal">/ 4.0</span>
                          {cand.has_overrides && (
                            <span className="w-2 h-2 rounded-full bg-amber-500 ml-1" title="Has manual HR override" />
                          )}
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400">Pending</span>
                      )}
                    </td>

                    <td className="py-4 px-4">
                      <span
                        className={`text-xs font-semibold px-2.5 py-1 rounded-full uppercase tracking-wider ${
                          cand.status === "advanced"
                            ? "bg-emerald-100 text-emerald-800"
                            : cand.status === "rejected"
                            ? "bg-red-100 text-red-800"
                            : cand.status === "withdrew"
                            ? "bg-slate-200 text-slate-700"
                            : "bg-blue-100 text-blue-800"
                        }`}
                      >
                        {cand.status.replace("_", " ")}
                      </span>
                    </td>

                    <td className="py-4 px-6 text-right">
                      <Link
                        href={`/hr/candidates/${cand.id}`}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-teal-50 text-teal-700 hover:bg-teal-100 font-medium text-xs transition-colors"
                      >
                        <span>Evaluate</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
