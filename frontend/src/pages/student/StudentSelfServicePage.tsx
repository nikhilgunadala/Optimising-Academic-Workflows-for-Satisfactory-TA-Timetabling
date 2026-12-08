import React, { useEffect, useState } from 'react';
import { studentApi } from '../../api/student';
import {
  StudentAvailability,
  StudentPreference,
  StudentExperience,
  TimeSlot,
  Subject,
} from '../../types';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  Heart,
  Plus,
  Trash2,
  Edit2,
  Clock,
  Sparkles,
  CheckCircle2,
  GraduationCap,
  CalendarX,
  Compass,
  Award,
} from 'lucide-react';

export const StudentSelfServicePage: React.FC = () => {
  const [preferencesList, setPreferencesList] = useState<StudentPreference[]>([]);
  const [experienceList, setExperienceList] = useState<StudentExperience[]>([]);
  const [availabilityList, setAvailabilityList] = useState<StudentAvailability[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [timeSlots, setTimeSlots] = useState<TimeSlot[]>([]);

  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Editing state for each of the 3 ranks (1, 2, 3)
  const [editingRank, setEditingRank] = useState<number | null>(null);
  const [formSubjectId, setFormSubjectId] = useState<string>('');
  const [formYearsExp, setFormYearsExp] = useState<number>(1);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Availability form state
  const [selectedSlotId, setSelectedSlotId] = useState('');
  const [availReason, setAvailReason] = useState('');
  const [isAvailSubmitting, setIsAvailSubmitting] = useState(false);

  const loadData = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const [pref, exp, avail, subs, slots] = await Promise.all([
        studentApi.getOwnPreferences(),
        studentApi.getOwnExperience(),
        studentApi.getOwnAvailability(),
        studentApi.getSubjects(),
        studentApi.getTimeSlots(),
      ]);
      setPreferencesList(pref || []);
      setExperienceList(exp || []);
      setAvailabilityList(avail || []);
      setSubjects(subs || []);
      setTimeSlots(slots || []);

      if (subs && subs.length > 0 && !formSubjectId) {
        setFormSubjectId(subs[0].id);
      }
      if (slots && slots.length > 0 && !selectedSlotId) {
        setSelectedSlotId(slots[0].id);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load preferences.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Save / Update a preference for a specific rank (1, 2, or 3)
  const handleSaveRank = async (rank: number) => {
    if (!formSubjectId) {
      setError('Please select a laboratory subject.');
      return;
    }

    // Check if another choice already uses this subject
    const alreadyChosenInOtherRank = preferencesList.find(
      (p) => p.subject_id === formSubjectId && p.preference_rank !== rank
    );
    if (alreadyChosenInOtherRank) {
      setError(`Subject is already selected as Choice #${alreadyChosenInOtherRank.preference_rank}. Please select a different subject.`);
      return;
    }

    try {
      setIsSubmitting(true);
      setError(null);

      // If an existing preference existed for this rank with a different subject, delete the old one
      const currentForRank = preferencesList.find((p) => p.preference_rank === rank);
      if (currentForRank && currentForRank.subject_id !== formSubjectId) {
        await Promise.allSettled([
          studentApi.deleteOwnPreference(currentForRank.subject_id),
          studentApi.deleteOwnExperience(currentForRank.subject_id),
        ]);
      }

      // Save preference & experience together
      await Promise.all([
        studentApi.setOwnPreference({
          subject_id: formSubjectId,
          preference_rank: rank,
        }),
        studentApi.declareOwnExperience({
          subject_id: formSubjectId,
          years_handled: Number(formYearsExp),
        }),
      ]);

      setSuccess(`Choice #${rank} saved successfully with ${formYearsExp} years experience.`);
      setEditingRank(null);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to save subject preference.');
    } finally {
      setIsSubmitting(false);
    }
  };

  // Remove a preference
  const handleRemoveRank = async (subjectId: string, rank: number) => {
    try {
      setIsSubmitting(true);
      setError(null);
      await Promise.allSettled([
        studentApi.deleteOwnPreference(subjectId),
        studentApi.deleteOwnExperience(subjectId),
      ]);
      setSuccess(`Choice #${rank} removed.`);
      if (editingRank === rank) setEditingRank(null);
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to remove preference.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const startEditRank = (rank: number, currentSubjectId?: string) => {
    setEditingRank(rank);
    if (currentSubjectId) {
      setFormSubjectId(currentSubjectId);
      const exp = experienceList.find((e) => e.subject_id === currentSubjectId);
      setFormYearsExp(exp ? exp.years_handled : 1);
    } else {
      // Pick first subject not already chosen
      const chosenIds = new Set(preferencesList.map((p) => p.subject_id));
      const availableSub = subjects.find((s) => !chosenIds.has(s.id));
      setFormSubjectId(availableSub ? availableSub.id : subjects[0]?.id || '');
      setFormYearsExp(1);
    }
  };

  // Availability handlers
  const handleAddAvailability = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSlotId) return;
    try {
      setIsAvailSubmitting(true);
      setError(null);
      await studentApi.declareOwnAvailability({
        time_slot_id: selectedSlotId,
        is_available: false,
        reason: availReason || 'Student academic / research obligation',
      });
      setSuccess('Availability exception recorded.');
      setAvailReason('');
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to declare availability exception.');
    } finally {
      setIsAvailSubmitting(false);
    }
  };

  const handleDeleteAvailability = async (timeSlotId: string) => {
    try {
      setError(null);
      await studentApi.deleteOwnAvailability(timeSlotId);
      setSuccess('Availability exception removed.');
      await loadData();
    } catch (err: any) {
      setError(err.message || 'Failed to remove exception.');
    }
  };

  if (isLoading) {
    return <LoadingSpinner message="Loading your preferences..." />;
  }

  // Get choice for rank 1, 2, 3
  const prefRank1 = preferencesList.find((p) => p.preference_rank === 1);
  const prefRank2 = preferencesList.find((p) => p.preference_rank === 2);
  const prefRank3 = preferencesList.find((p) => p.preference_rank === 3);

  const choices = [
    { rank: 1, title: 'Choice #1', subtitle: 'First Priority (Highest Weight)', pref: prefRank1, glow: 'card-hover-glow-cyan', badgeColor: 'purple' },
    { rank: 2, title: 'Choice #2', subtitle: 'Second Priority', pref: prefRank2, glow: 'card-hover-glow-blue', badgeColor: 'info' },
    { rank: 3, title: 'Choice #3', subtitle: 'Third Priority', pref: prefRank3, glow: 'card-hover-glow-emerald', badgeColor: 'neutral' },
  ];

  return (
    <div className="space-y-8 max-w-6xl mx-auto pb-12">
      {/* 1. Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
              Subject Preferences
            </h1>
            <Badge variant="purple" size="sm">Preference Portal</Badge>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Declare your top 3 preferred B.Tech laboratory subjects and your prior teaching experience. Higher experience increases assignment probability.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant={preferencesList.length === 3 ? 'success' : 'info'} size="md">
            {preferencesList.length} of 3 Choices Set
          </Badge>
        </div>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert type="success" onClose={() => setSuccess(null)}>{success}</Alert>}

      {/* 2. Priority Hierarchy Banner (Clean & Floating) */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 rounded-3xl p-6 sm:p-7 text-white border border-slate-800 shadow-xl card-hover-floating relative overflow-hidden">
        <div className="absolute top-0 right-0 -mr-16 -mt-16 w-64 h-64 rounded-full bg-cyan-500/10 blur-3xl pointer-events-none" />

        <div className="relative z-10 space-y-3">
          <div className="flex items-center gap-2 text-cyan-300 font-bold text-xs uppercase tracking-wider">
            <Sparkles className="w-4 h-4 text-cyan-400" />
            <span>How Laboratory Allocation Works</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-1 text-xs">
            <div className="p-4 rounded-2xl bg-white/5 border border-white/10 card-hover-floating">
              <div className="flex items-center gap-2 font-bold text-cyan-300 text-sm">
                <GraduationCap className="w-4 h-4" />
                <span>1. Faculty Guide</span>
              </div>
              <p className="text-slate-300 text-xs mt-1.5 leading-relaxed">
                Ph.D. students are assigned first to their own research guide's laboratory sessions.
              </p>
            </div>

            <div className="p-4 rounded-2xl bg-white/5 border border-white/10 card-hover-floating">
              <div className="flex items-center gap-2 font-bold text-purple-300 text-sm">
                <Compass className="w-4 h-4" />
                <span>2. Research Domain</span>
              </div>
              <p className="text-slate-300 text-xs mt-1.5 leading-relaxed">
                If guide sessions are full, matching departmental research domain labs are assigned next.
              </p>
            </div>

            <div className="p-4 rounded-2xl bg-white/5 border border-white/10 card-hover-floating">
              <div className="flex items-center gap-2 font-bold text-emerald-300 text-sm">
                <Award className="w-4 h-4" />
                <span>3. Preference &amp; Experience</span>
              </div>
              <p className="text-slate-300 text-xs mt-1.5 leading-relaxed">
                Your 3 choices are matched by priority rank and boosted by your years of experience.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* 3. Three Primary Choice Cards (Floating & Hover Lift) */}
      <div className="space-y-4">
        <h2 className="text-sm font-bold text-slate-800 uppercase tracking-wider flex items-center gap-2">
          <Heart className="w-4 h-4 text-cyan-600" />
          <span>Your 3 Subject Choices</span>
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {choices.map((c) => {
            const isEditing = editingRank === c.rank;
            const hasPref = Boolean(c.pref);
            const exp = hasPref ? experienceList.find((e) => e.subject_id === c.pref?.subject_id) : null;
            const years = exp ? exp.years_handled : 0;

            return (
              <div
                key={c.rank}
                className={`bg-white rounded-3xl border border-slate-200/90 p-6 card-hover-floating ${c.glow} flex flex-col justify-between shadow-sm relative group`}
              >
                <div>
                  {/* Card Header */}
                  <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                    <div>
                      <span className="font-extrabold text-sm text-slate-900 tracking-tight">{c.title}</span>
                      <p className="text-[11px] text-slate-400 font-medium">{c.subtitle}</p>
                    </div>
                    <Badge variant={c.badgeColor as any} size="sm">
                      Rank #{c.rank}
                    </Badge>
                  </div>

                  {/* Card Body */}
                  {isEditing ? (
                    /* Inline Editing Mode */
                    <div className="pt-4 space-y-3.5">
                      <div>
                        <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1">
                          Select Subject
                        </label>
                        <select
                          value={formSubjectId}
                          onChange={(e) => setFormSubjectId(e.target.value)}
                          className="w-full text-xs bg-slate-50 border border-slate-200 rounded-xl p-2.5 focus:outline-none focus:ring-2 focus:ring-cyan-500/20 focus:border-cyan-500 font-medium text-slate-800"
                        >
                          {subjects.map((s) => (
                            <option key={s.id} value={s.id}>
                              {s.code} - {s.name} (Yr {s.btech_year})
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1 flex items-center justify-between">
                          <span>Years of Experience</span>
                          <span className="text-[10px] text-cyan-600 font-semibold">Higher = High Weight</span>
                        </label>
                        <select
                          value={formYearsExp}
                          onChange={(e) => setFormYearsExp(Number(e.target.value))}
                          className="w-full text-xs bg-slate-50 border border-slate-200 rounded-xl p-2.5 focus:outline-none focus:ring-2 focus:ring-cyan-500/20 focus:border-cyan-500 font-medium text-slate-800"
                        >
                          <option value={0}>0 Years (No prior teaching)</option>
                          <option value={1}>1 Year Prior Experience</option>
                          <option value={2}>2 Years Prior Experience (High Probability)</option>
                          <option value={3}>3 Years Prior Experience (High Probability)</option>
                          <option value={4}>4 Years Prior Experience (Very High Probability)</option>
                          <option value={5}>5+ Years Prior Experience (Maximum Priority)</option>
                        </select>
                      </div>

                      <div className="pt-2 flex items-center gap-2">
                        <Button
                          variant="primary"
                          size="sm"
                          onClick={() => handleSaveRank(c.rank)}
                          disabled={isSubmitting}
                          className="flex-1"
                        >
                          {isSubmitting ? 'Saving...' : 'Save Choice'}
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setEditingRank(null)}
                          disabled={isSubmitting}
                        >
                          Cancel
                        </Button>
                      </div>
                    </div>
                  ) : hasPref ? (
                    /* Display Saved Choice */
                    <div className="pt-4 space-y-3">
                      <div>
                        <div className="text-base font-black text-slate-900 tracking-tight flex items-center gap-1.5">
                          <span>{c.pref?.subject_code}</span>
                        </div>
                        <div className="text-xs text-slate-600 font-medium mt-0.5 line-clamp-1">
                          {c.pref?.subject_name}
                        </div>
                      </div>

                      <div className="p-3 rounded-2xl bg-slate-50 border border-slate-100 space-y-1.5">
                        <div className="flex items-center justify-between text-xs">
                          <span className="text-slate-500 font-medium">Teaching Experience:</span>
                          <span className="font-bold text-slate-900">{years} {years === 1 ? 'Year' : 'Years'}</span>
                        </div>
                        <div className="flex items-center gap-1 text-[11px] font-semibold text-emerald-600">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>{years >= 2 ? 'High Probability Weight Active' : 'Preference Registered'}</span>
                        </div>
                      </div>
                    </div>
                  ) : (
                    /* Empty Slot */
                    <div className="py-8 text-center text-slate-400 space-y-2">
                      <div className="w-10 h-10 rounded-2xl bg-slate-50 border border-slate-100 flex items-center justify-center mx-auto text-slate-400">
                        <Plus className="w-5 h-5" />
                      </div>
                      <p className="text-xs font-semibold text-slate-600">Choice #{c.rank} Not Set</p>
                      <p className="text-[11px] text-slate-400 max-w-xs mx-auto">
                        Add a preferred subject to improve assignment matching.
                      </p>
                    </div>
                  )}
                </div>

                {/* Card Footer Actions */}
                {!isEditing && (
                  <div className="pt-4 mt-4 border-t border-slate-100 flex items-center gap-2">
                    {hasPref ? (
                      <>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => startEditRank(c.rank, c.pref?.subject_id)}
                          icon={<Edit2 className="w-3.5 h-3.5" />}
                          className="flex-1 text-xs"
                        >
                          Change
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleRemoveRank(c.pref!.subject_id, c.rank)}
                          icon={<Trash2 className="w-3.5 h-3.5 text-rose-500" />}
                          className="text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                          title="Remove choice"
                        />
                      </>
                    ) : (
                      <Button
                        variant="primary"
                        size="sm"
                        onClick={() => startEditRank(c.rank)}
                        icon={<Plus className="w-3.5 h-3.5" />}
                        className="w-full text-xs"
                      >
                        Select Choice #{c.rank}
                      </Button>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 4. Schedule Availability Exceptions (Optional Blockout Slots) */}
      <Card
        title="Schedule Availability Exceptions (Optional)"
        subtitle="Declare specific weekly time slots when you cannot take laboratory sessions due to doctoral courses or research"
      >
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Add Exception Form */}
          <form onSubmit={handleAddAvailability} className="space-y-3.5 lg:border-r lg:border-slate-100 lg:pr-6">
            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1">
                Time Slot to Block
              </label>
              <select
                value={selectedSlotId}
                onChange={(e) => setSelectedSlotId(e.target.value)}
                className="w-full text-xs bg-slate-50 border border-slate-200 rounded-xl p-2.5 focus:outline-none focus:ring-2 focus:ring-cyan-500/20 focus:border-cyan-500 text-slate-800 font-medium"
              >
                {timeSlots.map((ts) => (
                  <option key={ts.id} value={ts.id}>
                    {ts.day_of_week} Slot {ts.slot_index} ({ts.start_time.slice(0, 5)} - {ts.end_time.slice(0, 5)})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-600 mb-1">
                Reason / Note (Optional)
              </label>
              <input
                type="text"
                placeholder="e.g., Doctoral seminar, research field work"
                value={availReason}
                onChange={(e) => setAvailReason(e.target.value)}
                className="w-full text-xs bg-slate-50 border border-slate-200 rounded-xl p-2.5 focus:outline-none focus:ring-2 focus:ring-cyan-500/20 focus:border-cyan-500 text-slate-800"
              />
            </div>

            <Button
              type="submit"
              variant="secondary"
              size="sm"
              disabled={isAvailSubmitting}
              icon={<CalendarX className="w-3.5 h-3.5 text-rose-400" />}
              className="w-full text-xs"
            >
              {isAvailSubmitting ? 'Recording...' : 'Block Out Selected Time Slot'}
            </Button>
          </form>

          {/* Declared Exceptions List */}
          <div className="lg:col-span-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
              Active Blockout Slots ({availabilityList.length})
            </h3>

            {availabilityList.length === 0 ? (
              <div className="py-8 text-center text-slate-400">
                <Clock className="w-8 h-8 mx-auto text-slate-300 mb-1.5" />
                <p className="text-xs font-semibold text-slate-600">Full Weekly Availability Declared</p>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  You are currently available for all regular Monday–Friday lab slots.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {availabilityList.map((a) => {
                  const matchedSlot = timeSlots.find((ts) => ts.id === a.time_slot_id);
                  const timeText = matchedSlot ? `${matchedSlot.start_time.slice(0, 5)} - ${matchedSlot.end_time.slice(0, 5)} • ` : '';
                  return (
                    <div key={a.id} className="py-3 flex items-center justify-between gap-4 first:pt-0 last:pb-0">
                      <div>
                        <div className="font-bold text-xs text-slate-900">
                          {a.day_of_week} (Slot {a.slot_index})
                        </div>
                        <div className="text-[11px] text-slate-500 mt-0.5">
                          {timeText}{a.reason || 'Student declared conflict'}
                        </div>
                      </div>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleDeleteAvailability(a.time_slot_id)}
                        icon={<Trash2 className="w-3.5 h-3.5 text-rose-500" />}
                        className="text-xs text-rose-600 hover:bg-rose-50"
                      >
                        Remove
                      </Button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
};
