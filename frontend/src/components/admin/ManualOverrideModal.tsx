import React, { useState, useEffect } from 'react';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import { Badge } from '../common/Badge';
import { Alert } from '../common/Alert';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { manualOverrideApi } from '../../api/manualOverride';
import {
  CandidateOption,
  OverrideValidationResponse,
  ApplyOverrideResponse,
  ApiError,
} from '../../types';
import { UserCheck, UserX, AlertTriangle, CheckCircle2, Search } from 'lucide-react';

interface ManualOverrideModalProps {
  isOpen: boolean;
  onClose: () => void;
  versionId: string;
  versionTag: string;
  sessionId: string;
  subjectCode: string;
  subjectName: string;
  dayOfWeek: string;
  slotIndex: number;
  laboratoryRoom: string;
  currentStudentName?: string | null;
  currentStudentId?: string | null;
  onOverrideSuccess: (response: ApplyOverrideResponse) => void;
}

export const ManualOverrideModal: React.FC<ManualOverrideModalProps> = ({
  isOpen,
  onClose,
  versionId,
  versionTag,
  sessionId,
  subjectCode,
  subjectName,
  dayOfWeek,
  slotIndex,
  laboratoryRoom,
  currentStudentName,
  currentStudentId,
  onOverrideSuccess,
}) => {
  const [actionMode, setActionMode] = useState<'reassign' | 'remove'>('reassign');
  const [candidates, setCandidates] = useState<CandidateOption[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedStudentId, setSelectedStudentId] = useState<string>('');
  const [reason, setReason] = useState('');
  const [customRevisionTag, setCustomRevisionTag] = useState('');

  const [isLoadingCandidates, setIsLoadingCandidates] = useState(false);
  const [isValidating, setIsValidating] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [validationResult, setValidationResult] = useState<OverrideValidationResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Load candidate pool on open
  useEffect(() => {
    if (isOpen && sessionId && versionId) {
      loadCandidates();
      setSelectedStudentId('');
      setValidationResult(null);
      setErrorMessage(null);
      setReason('');
      setCustomRevisionTag('');
      setActionMode('reassign');
    }
  }, [isOpen, sessionId, versionId]);

  const loadCandidates = async () => {
    try {
      setIsLoadingCandidates(true);
      setErrorMessage(null);
      const data = await manualOverrideApi.getSessionCandidates(versionId, sessionId);
      setCandidates(data.candidates);
    } catch (err) {
      const apiErr = err as ApiError;
      setErrorMessage(apiErr.message || 'Failed to load candidate students for session.');
    } finally {
      setIsLoadingCandidates(false);
    }
  };

  const handleSelectStudent = async (studentId: string) => {
    setSelectedStudentId(studentId);
    setErrorMessage(null);

    if (!studentId) {
      setValidationResult(null);
      return;
    }

    try {
      setIsValidating(true);
      const res = await manualOverrideApi.validateOverride(versionId, sessionId, studentId);
      setValidationResult(res);
    } catch (err) {
      const apiErr = err as ApiError;
      setValidationResult({
        valid: false,
        message: apiErr.message || 'Validation request failed.',
        exclusion_reasons: ['SERVER_ERROR'],
      });
    } finally {
      setIsValidating(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);

    try {
      setIsSubmitting(true);
      if (actionMode === 'remove') {
        const res = await manualOverrideApi.removeAssignment(
          versionId,
          sessionId,
          reason || undefined,
          customRevisionTag || undefined
        );
        onOverrideSuccess(res);
        onClose();
      } else {
        if (!selectedStudentId) {
          setErrorMessage('Please select a replacement candidate.');
          return;
        }
        if (validationResult && !validationResult.valid) {
          setErrorMessage('Cannot apply override: Hard constraints are violated.');
          return;
        }

        const res = await manualOverrideApi.applyOverride(
          versionId,
          sessionId,
          selectedStudentId,
          reason || undefined,
          customRevisionTag || undefined
        );
        onOverrideSuccess(res);
        onClose();
      }
    } catch (err) {
      const apiErr = err as ApiError;
      setErrorMessage(apiErr.message || 'Failed to apply manual timetable adjustment.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const filteredCandidates = candidates.filter((c) => {
    const q = searchQuery.toLowerCase();
    return (
      c.full_name.toLowerCase().includes(q) ||
      c.registration_number.toLowerCase().includes(q) ||
      c.degree_program.toLowerCase().includes(q) ||
      (c.research_area && c.research_area.toLowerCase().includes(q))
    );
  });

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Manual Timetable Adjustment"
      description={`Post-scheduling administrative override for version ${versionTag}`}
      maxWidth="4xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4 text-xs">
        {/* Session Metadata Banner */}
        <div className="bg-slate-50 border border-slate-200 rounded-lg p-3 grid grid-cols-2 sm:grid-cols-4 gap-2">
          <div>
            <div className="text-[10px] text-slate-400 uppercase font-semibold">Subject</div>
            <div className="font-bold text-slate-800 font-mono">{subjectCode}</div>
            <div className="text-[11px] text-slate-600 truncate">{subjectName}</div>
          </div>
          <div>
            <div className="text-[10px] text-slate-400 uppercase font-semibold">Time Slot</div>
            <div className="font-semibold text-slate-800">{dayOfWeek} Slot {slotIndex}</div>
            <div className="text-[11px] text-slate-600">Room: {laboratoryRoom}</div>
          </div>
          <div>
            <div className="text-[10px] text-slate-400 uppercase font-semibold">Current TA</div>
            <div className="font-semibold text-slate-800">
              {currentStudentName || <span className="text-rose-600 italic">Unassigned</span>}
            </div>
          </div>
          <div>
            <div className="text-[10px] text-slate-400 uppercase font-semibold">Versioning Policy</div>
            <div className="text-emerald-700 font-medium">Non-destructive revision</div>
            <div className="text-[10px] text-slate-500">Clones version on commit</div>
          </div>
        </div>

        {errorMessage && (
          <Alert type="error" onClose={() => setErrorMessage(null)}>
            {errorMessage}
          </Alert>
        )}

        {/* Action Selector */}
        <div className="flex gap-2 border-b border-slate-200 pb-2">
          <button
            type="button"
            className={`px-3 py-1.5 rounded-lg font-medium transition-colors flex items-center gap-1.5 ${
              actionMode === 'reassign'
                ? 'bg-blue-600 text-white shadow-sm'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
            onClick={() => {
              setActionMode('reassign');
              setErrorMessage(null);
            }}
          >
            <UserCheck className="w-3.5 h-3.5" /> Reassign / Override TA
          </button>
          <button
            type="button"
            className={`px-3 py-1.5 rounded-lg font-medium transition-colors flex items-center gap-1.5 ${
              actionMode === 'remove'
                ? 'bg-rose-600 text-white shadow-sm'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
            onClick={() => {
              setActionMode('remove');
              setErrorMessage(null);
              setValidationResult(null);
            }}
          >
            <UserX className="w-3.5 h-3.5" /> Unassign / Remove TA
          </button>
        </div>

        {actionMode === 'reassign' ? (
          <div className="space-y-3">
            {/* Search candidate input */}
            <div className="flex items-center gap-2">
              <div className="relative flex-1">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
                <input
                  type="text"
                  placeholder="Search candidate by name, reg no, or degree..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-8 pr-3 py-1.5 border border-slate-300 rounded-lg text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                />
              </div>
            </div>

            {/* Candidate List */}
            {isLoadingCandidates ? (
              <LoadingSpinner message="Evaluating candidates against hard constraints..." />
            ) : filteredCandidates.length === 0 ? (
              <div className="p-4 text-center text-slate-400 bg-slate-50 border rounded-lg">
                No matching students found in candidate pool.
              </div>
            ) : (
              <div className="border border-slate-200 rounded-lg overflow-hidden max-h-52 overflow-y-auto divide-y divide-slate-100">
                {filteredCandidates.map((c) => {
                  const isSelected = selectedStudentId === c.student_id;
                  const isCurrent = currentStudentId === c.student_id;
                  return (
                    <div
                      key={c.student_id}
                      onClick={() => handleSelectStudent(c.student_id)}
                      className={`p-2.5 cursor-pointer flex items-center justify-between transition-colors ${
                        isSelected
                          ? 'bg-blue-50 border-l-4 border-l-blue-600'
                          : 'hover:bg-slate-50'
                      }`}
                    >
                      <div className="space-y-0.5">
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-slate-900">{c.full_name}</span>
                          <span className="font-mono text-slate-500 text-[11px]">
                            ({c.registration_number})
                          </span>
                          <Badge variant={c.degree_program === 'MTECH' ? 'info' : 'purple'}>
                            {c.degree_program}
                          </Badge>
                          {isCurrent && (
                            <Badge variant="neutral">Currently Assigned</Badge>
                          )}
                        </div>
                        {c.research_area && (
                          <div className="text-[10px] text-slate-500">
                            Research Area: {c.research_area}
                          </div>
                        )}
                      </div>

                      <div className="flex items-center gap-1.5 flex-wrap justify-end">
                        {c.can_assign ? (
                          <Badge variant="success">Eligible & Available</Badge>
                        ) : (
                          <Badge variant="danger">
                            {c.has_overlap
                              ? 'Overlap Conflict'
                              : !c.is_available
                              ? 'Unavailable Exception'
                              : 'Ineligible'}
                          </Badge>
                        )}
                        {c.guide_matched && <Badge variant="info">Guide Match</Badge>}
                        {c.domain_matched && <Badge variant="purple">Domain Match</Badge>}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* Live Validation Feedback */}
            {isValidating && (
              <div className="text-slate-500 flex items-center gap-1.5 italic py-1">
                <LoadingSpinner message="Validating hard constraints..." />
              </div>
            )}

            {validationResult && !isValidating && (
              <div
                className={`p-3 rounded-lg border flex items-start gap-2.5 ${
                  validationResult.valid
                    ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                    : 'bg-rose-50 border-rose-200 text-rose-800'
                }`}
              >
                {validationResult.valid ? (
                  <CheckCircle2 className="w-4 h-4 text-emerald-600 mt-0.5 flex-shrink-0" />
                ) : (
                  <AlertTriangle className="w-4 h-4 text-rose-600 mt-0.5 flex-shrink-0" />
                )}
                <div>
                  <div className="font-bold">
                    {validationResult.valid
                      ? 'Hard Constraints Verified'
                      : `Violation: Category ${validationResult.conflict_category || 'Constraint Failure'}`}
                  </div>
                  <div className="text-[11px] mt-0.5">{validationResult.message}</div>
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-amber-900 space-y-1">
            <div className="font-bold flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4 text-amber-600" />
              Unassign Session Notice
            </div>
            <div className="text-[11px]">
              This action will remove the assigned TA from this session in a newly created revision.
              The session will be marked as unassigned and logged in the diagnostic conflict table.
            </div>
          </div>
        )}

        {/* Reason and Custom Tag */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">
              Adjustment Reason (Audit Log)
            </label>
            <input
              type="text"
              placeholder="e.g., Guide request, medical leave, scheduling correction..."
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="w-full px-3 py-1.5 border border-slate-300 rounded-lg text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">
              Custom Revision Tag (Optional)
            </label>
            <input
              type="text"
              placeholder={`Default: auto-incremented revision`}
              value={customRevisionTag}
              onChange={(e) => setCustomRevisionTag(e.target.value)}
              className="w-full px-3 py-1.5 border border-slate-300 rounded-lg text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
            />
          </div>
        </div>

        {/* Modal Actions */}
        <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-200">
          <Button type="button" variant="ghost" onClick={onClose} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button
            type="submit"
            variant={actionMode === 'remove' ? 'danger' : 'primary'}
            disabled={
              isSubmitting ||
              (actionMode === 'reassign' &&
                (!selectedStudentId || isValidating || (validationResult !== null && !validationResult.valid)))
            }
          >
            {isSubmitting
              ? 'Creating Revision...'
              : actionMode === 'remove'
              ? 'Confirm TA Removal'
              : 'Apply TA Override'}
          </Button>
        </div>
      </form>
    </Modal>
  );
};
