import React, { useEffect, useState } from 'react';
import { schedulingApi } from '../../api/scheduling';
import { exportsApi } from '../../api/exports';
import { PreflightReport, SessionCandidateGraph, TimetableVersionSummary } from '../../types';
import { Card } from '../../components/common/Card';
import { Badge } from '../../components/common/Badge';
import { Button } from '../../components/common/Button';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  Activity,
  AlertTriangle,
  UserX,
  CalendarX,
  GitBranch,
  Shield,
  HelpCircle,
  FileWarning,
  FileText,
  FileSpreadsheet,
} from 'lucide-react';

export const DiagnosticsPage: React.FC = () => {
  const [preflightData, setPreflightData] = useState<PreflightReport | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>('ALL');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [versions, setVersions] = useState<TimetableVersionSummary[]>([]);
  const [selectedVersionId, setSelectedVersionId] = useState<string>('');
  const [exportError, setExportError] = useState<string | null>(null);
  const [isExporting, setIsExporting] = useState(false);

  const fetchDiagnostics = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await schedulingApi.runPreflight('STRICT');
      setPreflightData(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load pre-flight diagnostics.');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchVersions = async () => {
    try {
      const vers = await schedulingApi.listTimetableVersions();
      setVersions(vers);
      if (vers && vers.length > 0 && !selectedVersionId) {
        setSelectedVersionId(vers[0].id);
      }
    } catch {
      // Non-blocking: version list could be empty prior to first scheduler execution
    }
  };

  useEffect(() => {
    fetchDiagnostics();
    fetchVersions();
  }, []);

  const handleExportPdf = async () => {
    if (!selectedVersionId) {
      setExportError('Please select a timetable version to export diagnostics.');
      return;
    }
    try {
      setExportError(null);
      setIsExporting(true);
      await exportsApi.exportDiagnosticsPdf(selectedVersionId);
    } catch (err: any) {
      setExportError(err.message || 'Failed to export diagnostics PDF.');
    } finally {
      setIsExporting(false);
    }
  };

  const handleExportExcel = async () => {
    if (!selectedVersionId) {
      setExportError('Please select a timetable version to export diagnostics.');
      return;
    }
    try {
      setExportError(null);
      setIsExporting(true);
      await exportsApi.exportDiagnosticsExcel(selectedVersionId);
    } catch (err: any) {
      setExportError(err.message || 'Failed to export diagnostics Excel.');
    } finally {
      setIsExporting(false);
    }
  };

  const categories = [
    {
      id: 'A',
      title: 'Category A — No Eligible Students',
      description: 'Hard degree eligibility rules exclude all students in the university candidate pool.',
      icon: UserX,
      color: 'border-rose-300 bg-rose-50/50 text-rose-800',
    },
    {
      id: 'B',
      title: 'Category B — Eligible but Unavailable',
      description: 'Hard-eligible students exist, but all are blocked at this specific time slot due to declared exceptions.',
      icon: CalendarX,
      color: 'border-amber-300 bg-amber-50/50 text-amber-800',
    },
    {
      id: 'C',
      title: 'Category C — Concurrency & Capacity Conflict',
      description: 'Multiple concurrent sessions at the same slot compete for a limited shared candidate pool.',
      icon: GitBranch,
      color: 'border-sky-300 bg-sky-50/50 text-sky-800',
    },
    {
      id: 'D',
      title: 'Category D — Secondary Hard Constraint',
      description: 'Reserved strictly for future approved hard constraints. Never implies a weekly session cap or workload quota.',
      icon: Shield,
      color: 'border-purple-300 bg-purple-50/50 text-purple-800',
    },
    {
      id: 'E',
      title: 'Category E — Optimization Tradeoff',
      description: 'Higher-order lexicographic passes prioritized alternate assignments to maximize global objective values.',
      icon: HelpCircle,
      color: 'border-indigo-300 bg-indigo-50/50 text-indigo-800',
    },
    {
      id: 'F',
      title: 'Category F — Invalid Session Data',
      description: 'Session has invalid or missing room, slot, faculty, or section relational attributes.',
      icon: FileWarning,
      color: 'border-red-400 bg-red-50/60 text-red-900',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Pre-Flight Feasibility Diagnostics</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Diagnostic classification system identifying unassigned session causes prior to solver execution
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {versions.length > 0 && (
            <select
              value={selectedVersionId}
              onChange={(e) => {
                setSelectedVersionId(e.target.value);
                setExportError(null);
              }}
              className="text-xs px-2.5 py-1.5 border border-slate-300 rounded bg-white text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500 font-medium"
              aria-label="Select Timetable Version for Export"
            >
              <option value="">-- Select Version for Export --</option>
              {versions.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.version_tag} ({v.unassigned_sessions} conflicts)
                </option>
              ))}
            </select>
          )}

          <Button
            variant="secondary"
            size="sm"
            disabled={!selectedVersionId || isExporting}
            onClick={handleExportPdf}
            icon={<FileText className="w-4 h-4 text-rose-600" />}
          >
            Export PDF
          </Button>

          <Button
            variant="secondary"
            size="sm"
            disabled={!selectedVersionId || isExporting}
            onClick={handleExportExcel}
            icon={<FileSpreadsheet className="w-4 h-4 text-emerald-600" />}
          >
            Export Excel
          </Button>

          <Button
            variant="primary"
            size="sm"
            onClick={fetchDiagnostics}
            isLoading={isLoading}
            icon={<Activity className="w-4 h-4" />}
          >
            Refresh Diagnostics
          </Button>
        </div>
      </div>

      {exportError && <Alert type="error">{exportError}</Alert>}
      {error && <Alert type="error">{error}</Alert>}

      {/* Categories Guide */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {categories.map((cat) => {
          const Icon = cat.icon;
          return (
            <div
              key={cat.id}
              className={`p-4 rounded-xl border ${cat.color} transition-all`}
            >
              <div className="flex items-center gap-2 mb-1.5 font-bold text-xs">
                <Icon className="w-4 h-4 shrink-0" />
                <span>{cat.title}</span>
              </div>
              <p className="text-[11px] text-slate-600 leading-relaxed">{cat.description}</p>
            </div>
          );
        })}
      </div>

      {isLoading ? (
        <LoadingSpinner message="Evaluating diagnostic candidate graphs..." />
      ) : preflightData ? (
        <Card
          title="Diagnostic Analysis Report"
          subtitle={`Analyzed ${preflightData.total_sessions} active sessions across the university timetable`}
        >
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-center mb-6">
            <div className="p-3 bg-slate-50 rounded-lg border">
              <div className="text-xl font-bold text-slate-900">{preflightData.total_sessions}</div>
              <div className="text-[10px] text-slate-500 uppercase mt-0.5">Total Sessions</div>
            </div>
            <div className="p-3 bg-emerald-50 rounded-lg border border-emerald-200">
              <div className="text-xl font-bold text-emerald-700">
                {preflightData.sessions_with_available_candidates}
              </div>
              <div className="text-[10px] text-emerald-600 uppercase mt-0.5">Feasible Before Solve</div>
            </div>
            <div className="p-3 bg-rose-50 rounded-lg border border-rose-200">
              <div className="text-xl font-bold text-rose-700">{preflightData.category_a_sessions}</div>
              <div className="text-[10px] text-rose-600 uppercase mt-0.5">Category A (Zero TAs)</div>
            </div>
            <div className="p-3 bg-amber-50 rounded-lg border border-amber-200">
              <div className="text-xl font-bold text-amber-700">{preflightData.category_b_sessions}</div>
              <div className="text-[10px] text-amber-600 uppercase mt-0.5">Category B (All Busy)</div>
            </div>
          </div>

          {/* Detailed Session Summaries */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Evaluated Session Candidate Summaries
            </h4>
            <div className="divide-y divide-slate-100 border border-slate-200 rounded-lg overflow-hidden max-h-96 overflow-y-auto">
              {preflightData.session_candidate_summaries.map((s) => (
                <div key={s.session_id} className="p-3 flex items-center justify-between text-xs hover:bg-slate-50">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-slate-900">{s.subject_code}</span>
                      <span className="text-slate-500 truncate max-w-xs">{s.subject_name}</span>
                      <Badge variant="neutral">{s.laboratory_room}</Badge>
                    </div>
                    <div className="text-[11px] text-slate-400 mt-0.5">
                      {s.day_of_week} Slot {s.slot_index} &bull; Section {s.section_name} (Year {s.canonical_btech_year})
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    {s.diagnostic_category ? (
                      <Badge variant="danger">Cat {s.diagnostic_category}</Badge>
                    ) : (
                      <Badge variant="success">Feasible</Badge>
                    )}
                    <span className="text-[11px] text-slate-500">
                      {s.available_eligible_count} / {s.total_eligible_count} TAs available
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </Card>
      ) : null}
    </div>
  );
};
