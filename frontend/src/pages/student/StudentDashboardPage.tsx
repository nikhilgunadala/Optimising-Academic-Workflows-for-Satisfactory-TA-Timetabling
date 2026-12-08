import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { studentApi } from '../../api/student';
import { StudentProfileResponse, SchedulingAssignmentResult } from '../../types';
import { Card } from '../../components/common/Card';
import { Badge } from '../../components/common/Badge';
import { Button } from '../../components/common/Button';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  User,
  GraduationCap,
  CalendarCheck,
  Sliders,
  AlertTriangle,
  CheckCircle2,
  BookOpen,
  ArrowRight,
  Clock,
  MapPin,
  Calendar,
} from 'lucide-react';

export const StudentDashboardPage: React.FC = () => {
  const [profile, setProfile] = useState<StudentProfileResponse | null>(null);
  const [assignments, setAssignments] = useState<SchedulingAssignmentResult[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadDashboardData = async () => {
      try {
        setIsLoading(true);
        const [prof, assign] = await Promise.all([
          studentApi.getOwnProfile(),
          studentApi.getOwnTimetable(),
        ]);
        setProfile(prof);
        setAssignments(assign);
      } catch (err: any) {
        setError(err.message || 'Failed to load student profile.');
      } finally {
        setIsLoading(false);
      }
    };
    loadDashboardData();
  }, []);

  if (isLoading) {
    return <LoadingSpinner message="Loading your student profile and timetable records..." />;
  }

  if (error || !profile) {
    return (
      <Alert type="error" title="Failed to Load Student Profile">
        {error || 'Unable to retrieve authenticated student profile.'}
      </Alert>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Banner for Scheduling Eligibility or Published Timetable */}
      {assignments.length > 0 ? (
        <div className="p-4 bg-gradient-to-r from-emerald-500/10 via-brand-500/10 to-indigo-500/10 border border-emerald-300 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-600 text-white flex items-center justify-center shrink-0 shadow-sm shadow-emerald-600/30">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900 leading-tight">Official Allocation Schedule Published</h3>
              <p className="text-xs text-slate-600 mt-0.5">
                Your schedule is ready: you have <strong className="text-emerald-700">{assignments.length} assigned laboratory sessions</strong> this semester.
              </p>
            </div>
          </div>
          <Link to="/student/timetable">
            <Button variant="primary" size="sm" icon={<CalendarCheck className="w-4 h-4" />}>
              View Full Timetable
            </Button>
          </Link>
        </div>
      ) : !profile.is_eligible ? (
        <Alert
          type="warning"
          title="Scheduling Eligibility Notice"
          className="shadow-xs"
        >
          Your student profile is currently marked as{' '}
          <strong className="underline">Ineligible for TA Allocation</strong> according to
          departmental or academic policy. You have full access to view this portal and submit
          preferences, but the scheduling system will not assign you to B.Tech lab sessions
          until an administrator updates your eligibility status.
        </Alert>
      ) : (
        <Alert
          type="success"
          title="Eligible for Teaching Assistantship"
          className="shadow-xs"
        >
          Your profile is in good standing and actively eligible for B.Tech laboratory assignments.
        </Alert>
      )}

      {/* Profile Overview Card & Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card
          className="md:col-span-2"
          title={
            <div className="flex items-center gap-2">
              <User className="w-5 h-5 text-brand-600" />
              <span>Student Profile Information</span>
            </div>
          }
          subtitle="Institutional identity details from the University Academic Registry"
        >
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
            <div>
              <p className="text-xs text-slate-400 font-medium uppercase">Full Name</p>
              <p className="font-semibold text-slate-900 mt-0.5">{profile.full_name}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400 font-medium uppercase">Registration No.</p>
              <p className="font-mono font-bold text-brand-700 mt-0.5">
                {profile.registration_number}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-400 font-medium uppercase">Degree Program</p>
              <div className="mt-0.5">
                <Badge variant={profile.degree_program === 'PHD' ? 'purple' : 'info'}>
                  {profile.degree_program === 'PHD' ? 'Ph.D.' : 'M.Tech'}
                </Badge>
              </div>
            </div>
            <div>
              <p className="text-xs text-slate-400 font-medium uppercase">Department</p>
              <p className="font-medium text-slate-800 mt-0.5">{profile.department_code}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400 font-medium uppercase">Enrollment Year</p>
              <p className="font-medium text-slate-800 mt-0.5">{profile.enrollment_year}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400 font-medium uppercase">Allocation Status</p>
              <div className="mt-0.5">
                <Badge variant={profile.is_eligible ? 'success' : 'warning'}>
                  {profile.is_eligible ? 'Eligible' : 'Ineligible'}
                </Badge>
              </div>
            </div>
            <div className="sm:col-span-2">
              <p className="text-xs text-slate-400 font-medium uppercase">Guide Faculty</p>
              <p className="font-medium text-slate-800 mt-0.5">
                {profile.guide_faculty_name || 'Not assigned / Independent'}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-400 font-medium uppercase">Research Area</p>
              <p className="font-medium text-slate-800 mt-0.5">
                {profile.research_area || 'General'}
              </p>
            </div>
          </div>
        </Card>

        {/* Quick Summary Card */}
        <Card
          title="TA Workload Commitment"
          subtitle="Policy target vs active allocated sessions"
        >
          {(() => {
            const isPhd = profile.degree_program === 'PHD';
            const targetSlots = isPhd ? 3 : 2;
            const targetHours = isPhd ? 6 : 4;
            const currentSlots = assignments.length;
            const currentHours = currentSlots * 2;
            const isFulfilled = currentSlots === targetSlots;

            return (
              <div className="space-y-4">
                <div className="text-center py-2">
                  <div className="flex items-center justify-center gap-2">
                    <span className="text-4xl font-extrabold text-brand-600">
                      {currentSlots}
                    </span>
                    <span className="text-slate-400 text-xl font-medium">/ {targetSlots}</span>
                  </div>
                  <p className="text-xs font-bold text-slate-700 uppercase tracking-wider mt-1">
                    Allocated Lab Slots
                  </p>
                  <p className="text-sm font-semibold text-slate-800 mt-1">
                    {currentHours} hrs/week
                  </p>
                </div>

                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200/80 text-xs space-y-1.5">
                  <div className="flex justify-between items-center">
                    <span className="text-slate-500">Degree Policy:</span>
                    <span className="font-bold text-slate-800">{isPhd ? 'Ph.D. Scholar' : 'M.Tech Candidate'}</span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-slate-500">Weekly Workload Target:</span>
                    <span className="font-bold text-brand-700">{targetSlots} slots ({targetHours} hours/week)</span>
                  </div>
                  <div className="flex justify-between items-center pt-1 border-t border-slate-200">
                    <span className="text-slate-500">Status:</span>
                    {isFulfilled ? (
                      <Badge variant="success" size="sm">Fully Allotted ({targetHours} hrs)</Badge>
                    ) : currentSlots > 0 ? (
                      <Badge variant="info" size="sm">{currentHours} / {targetHours} hrs</Badge>
                    ) : (
                      <Badge variant="warning" size="sm">Pending Allocation</Badge>
                    )}
                  </div>
                </div>

                <div className="pt-2 border-t border-slate-100 flex flex-col gap-2">
                  <Link to="/student/timetable">
                    <Button
                      variant="primary"
                      size="sm"
                      className="w-full"
                      icon={<CalendarCheck className="w-4 h-4" />}
                    >
                      View My Weekly Schedule
                    </Button>
                  </Link>
                  <Link to="/student/preference">
                    <Button
                      variant="outline"
                      size="sm"
                      className="w-full"
                      icon={<Sliders className="w-4 h-4" />}
                    >
                      Manage Preferences
                    </Button>
                  </Link>
                </div>
              </div>
            );
          })()}
        </Card>
      </div>

      {/* Assigned Sessions Preview */}
      <Card
        title="Active Lab Assignments"
        subtitle="Laboratory sessions scheduled for this academic semester"
        action={
          <Link to="/student/timetable">
            <Button variant="ghost" size="sm" icon={<ArrowRight className="w-4 h-4" />}>
              Full Timetable
            </Button>
          </Link>
        }
      >
        {assignments.length === 0 ? (
          <div className="py-8 text-center text-slate-400">
            <CalendarCheck className="w-10 h-10 mx-auto text-slate-300 mb-2" />
            <p className="font-medium text-slate-600">No lab assignments allocated yet.</p>
            <p className="text-xs text-slate-400 mt-1">
              Either the timetable has not been generated by the administrator or no feasible sessions were matched.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {assignments.map((a) => (
              <div
                key={a.assignment_id}
                className="py-3 flex items-center justify-between gap-4 first:pt-0 last:pb-0"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900 text-sm">{a.subject_code}</span>
                    <span className="text-slate-600 text-xs">&bull; {a.subject_name}</span>
                    <Badge variant="neutral">{a.laboratory_room}</Badge>
                  </div>
                  <div className="text-xs text-slate-500 mt-1 flex items-center gap-3">
                    <span>
                      {a.day_of_week} (Slot {a.slot_index})
                    </span>
                    <span>Faculty: {a.faculty_name}</span>
                  </div>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  <Badge variant="info">Assigned TA</Badge>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
};
