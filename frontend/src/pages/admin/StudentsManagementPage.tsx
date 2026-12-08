import React, { useEffect, useState, useMemo } from 'react';
import { adminApi } from '../../api/admin';
import {
  StudentListItem,
  Department,
  Faculty,
  DegreeProgram,
  ApiError,
} from '../../types';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Modal } from '../../components/common/Modal';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  UserPlus,
  Edit2,
  Trash2,
  Search,
  Filter,
  CheckCircle2,
  XCircle,
  ShieldAlert,
  ShieldCheck,
  Users,
  GraduationCap,
  Sparkles,
  RefreshCw,
  Ban,
  Unlock,
} from 'lucide-react';

export const StudentsManagementPage: React.FC = () => {
  const [students, setStudents] = useState<StudentListItem[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [faculty, setFaculty] = useState<Faculty[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [degreeFilter, setDegreeFilter] = useState<string>('ALL');
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'ACTIVE' | 'BLOCKED'>('ALL');
  const [eligibilityFilter, setEligibilityFilter] = useState<'ALL' | 'ELIGIBLE' | 'INELIGIBLE'>('ALL');
  const [deptFilter, setDeptFilter] = useState<string>('ALL');

  // Modals
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [isDeleteOpen, setIsDeleteOpen] = useState(false);
  const [selectedStudent, setSelectedStudent] = useState<StudentListItem | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  // Form states
  const [formData, setFormData] = useState({
    email: '',
    registration_number: '',
    full_name: '',
    department_id: '',
    degree_program: 'MTECH' as DegreeProgram,
    enrollment_year: new Date().getFullYear(),
    guide_faculty_id: '',
    research_area: '',
    initial_password: 'Student@123',
    is_eligible: true,
    is_active: true,
  });

  const loadData = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const [stuData, deptData, facData] = await Promise.all([
        adminApi.listStudents(),
        adminApi.listDepartments(),
        adminApi.listFaculty(),
      ]);
      setStudents(stuData);
      setDepartments(deptData);
      setFaculty(facData);
      if (deptData.length > 0 && !formData.department_id) {
        setFormData((prev) => ({ ...prev, department_id: deptData[0].id }));
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load students directory.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Filtered dataset
  const filteredStudents = useMemo(() => {
    return students.filter((s) => {
      const term = searchTerm.toLowerCase();
      const matchesSearch =
        s.full_name.toLowerCase().includes(term) ||
        s.registration_number.toLowerCase().includes(term) ||
        s.email.toLowerCase().includes(term) ||
        (s.research_area && s.research_area.toLowerCase().includes(term));

      const matchesDegree = degreeFilter === 'ALL' || s.degree_program === degreeFilter;
      const matchesStatus =
        statusFilter === 'ALL' ||
        (statusFilter === 'ACTIVE' && s.is_active) ||
        (statusFilter === 'BLOCKED' && !s.is_active);
      const matchesEligibility =
        eligibilityFilter === 'ALL' ||
        (eligibilityFilter === 'ELIGIBLE' && s.is_eligible) ||
        (eligibilityFilter === 'INELIGIBLE' && !s.is_eligible);
      const matchesDept = deptFilter === 'ALL' || s.department_id === deptFilter;

      return matchesSearch && matchesDegree && matchesStatus && matchesEligibility && matchesDept;
    });
  }, [students, searchTerm, degreeFilter, statusFilter, eligibilityFilter, deptFilter]);

  // Top KPIs
  const stats = useMemo(() => {
    const total = students.length;
    const mtech = students.filter((s) => s.degree_program === 'MTECH').length;
    const phd = students.filter((s) => s.degree_program === 'PHD').length;
    const active = students.filter((s) => s.is_active).length;
    const blocked = students.filter((s) => !s.is_active).length;
    return { total, mtech, phd, active, blocked };
  }, [students]);

  // 1. CREATE STUDENT
  const handleCreateStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setActionLoading(true);
      setError(null);
      await adminApi.createStudent({
        email: formData.email.trim(),
        registration_number: formData.registration_number.trim().toUpperCase(),
        full_name: formData.full_name.trim(),
        department_id: formData.department_id,
        degree_program: formData.degree_program,
        enrollment_year: Number(formData.enrollment_year),
        guide_faculty_id: formData.guide_faculty_id || null,
        research_area: formData.research_area ? formData.research_area.trim() : null,
        initial_password: formData.initial_password || 'Student@123',
        is_eligible: formData.is_eligible,
      });
      setSuccess(`Student ${formData.registration_number.toUpperCase()} created successfully.`);
      setIsCreateOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to create student account.');
    } finally {
      setActionLoading(false);
    }
  };

  // 2. EDIT STUDENT
  const handleEditStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedStudent) return;
    try {
      setActionLoading(true);
      setError(null);
      await adminApi.updateStudent(selectedStudent.id, {
        full_name: formData.full_name.trim(),
        department_id: formData.department_id,
        degree_program: formData.degree_program,
        enrollment_year: Number(formData.enrollment_year),
        guide_faculty_id: formData.guide_faculty_id || null,
        research_area: formData.research_area ? formData.research_area.trim() : null,
        is_eligible: formData.is_eligible,
        is_active: formData.is_active,
      });
      setSuccess(`Student ${selectedStudent.registration_number} profile updated.`);
      setIsEditOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to update student profile.');
    } finally {
      setActionLoading(false);
    }
  };

  // 3. BLOCK / UNBLOCK TOGGLE
  const handleToggleBlock = async (student: StudentListItem) => {
    const nextActive = !student.is_active;
    const actionLabel = nextActive ? 'Unblock' : 'Block';
    try {
      setActionLoading(true);
      setError(null);
      await adminApi.updateStudent(student.id, {
        is_active: nextActive,
        is_eligible: nextActive, // Blocking also sets scheduling eligibility to false
      });
      setSuccess(`Student ${student.registration_number} has been ${actionLabel.toLowerCase()}ed.`);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || `Failed to ${actionLabel.toLowerCase()} student.`);
    } finally {
      setActionLoading(false);
    }
  };

  // 4. DELETE STUDENT
  const handleDeleteStudent = async (hardDelete: boolean = false) => {
    if (!selectedStudent) return;
    try {
      setActionLoading(true);
      setError(null);
      const res = await adminApi.deactivateStudent(selectedStudent.id, hardDelete);
      setSuccess(res.message || `Student ${selectedStudent.registration_number} deleted.`);
      setIsDeleteOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to delete student.');
    } finally {
      setActionLoading(false);
    }
  };

  const openEditModal = (s: StudentListItem) => {
    setSelectedStudent(s);
    setFormData({
      email: s.email,
      registration_number: s.registration_number,
      full_name: s.full_name,
      department_id: s.department_id,
      degree_program: s.degree_program,
      enrollment_year: s.enrollment_year,
      guide_faculty_id: s.guide_faculty_id || '',
      research_area: s.research_area || '',
      initial_password: '',
      is_eligible: s.is_eligible,
      is_active: s.is_active,
    });
    setIsEditOpen(true);
  };

  const openDeleteModal = (s: StudentListItem) => {
    setSelectedStudent(s);
    setIsDeleteOpen(true);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">Teaching Assistant Management</h2>
            <Badge variant="purple" size="sm">Admin Portal</Badge>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Manage M.Tech &amp; Ph.D. assistantship candidates, eligibility rules, and account access
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={loadData}
            icon={<RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />}
          >
            Refresh
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={() => {
              setFormData({
                email: '',
                registration_number: '',
                full_name: '',
                department_id: departments[0]?.id || '',
                degree_program: 'MTECH',
                enrollment_year: new Date().getFullYear(),
                guide_faculty_id: '',
                research_area: '',
                initial_password: 'Student@123',
                is_eligible: true,
                is_active: true,
              });
              setIsCreateOpen(true);
            }}
            icon={<UserPlus className="w-4 h-4" />}
          >
            Add New Student
          </Button>
        </div>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert type="success" onClose={() => setSuccess(null)}>{success}</Alert>}

      {/* KPI Stat Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-blue">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Total TAs</span>
            <Users className="w-4 h-4 text-brand-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-slate-900">{stats.total}</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-purple">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">M.Tech</span>
            <GraduationCap className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-indigo-600">{stats.mtech}</div>
          <div className="text-[10px] text-slate-400">Year 1 &amp; C Prog Labs</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-cyan">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Ph.D.</span>
            <GraduationCap className="w-4 h-4 text-purple-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-purple-600">{stats.phd}</div>
          <div className="text-[10px] text-slate-400">Years 2, 3 &amp; 4 Labs</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-emerald">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Active</span>
            <ShieldCheck className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-emerald-600">{stats.active}</div>
          <div className="text-[10px] text-emerald-600 font-medium">Eligible for Login</div>
        </div>
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-rose">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Blocked</span>
            <ShieldAlert className="w-4 h-4 text-rose-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-rose-600">{stats.blocked}</div>
          <div className="text-[10px] text-rose-500 font-medium">Access Restricted</div>
        </div>
      </div>

      {/* Modern Filter & Search Controls */}
      <Card bodyClassName="p-3.5">
        <div className="flex flex-col md:flex-row gap-3 items-center justify-between">
          <div className="relative w-full md:w-80">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search by name, reg no, email, domain..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2 w-full md:w-auto">
            {/* Degree Filter */}
            <select
              aria-label="Degree filter"
              value={degreeFilter}
              onChange={(e) => setDegreeFilter(e.target.value)}
              className="px-2.5 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg text-slate-700 focus:outline-none"
            >
              <option value="ALL">All Degrees</option>
              <option value="MTECH">M.Tech Only</option>
              <option value="PHD">Ph.D. Only</option>
            </select>

            {/* Eligibility Filter */}
            <select
              aria-label="Eligibility filter"
              value={eligibilityFilter}
              onChange={(e) => setEligibilityFilter(e.target.value as any)}
              className="px-2.5 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg text-slate-700 focus:outline-none"
            >
              <option value="ALL">All Eligibility</option>
              <option value="ELIGIBLE">Eligible Only</option>
              <option value="INELIGIBLE">Ineligible Only</option>
            </select>

            {/* Department Filter */}
            <select
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
              className="px-2.5 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg text-slate-700 focus:outline-none"
            >
              <option value="ALL">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
              ))}
            </select>

            {/* Status Filter */}
            <div className="flex items-center gap-1 bg-slate-100 p-0.5 rounded-lg text-xs">
              <button
                type="button"
                onClick={() => setStatusFilter('ALL')}
                className={`px-2 py-1 rounded-md text-[11px] font-medium transition-colors ${
                  statusFilter === 'ALL' ? 'bg-white shadow-xs text-slate-900' : 'text-slate-500 hover:text-slate-900'
                }`}
              >
                All Status
              </button>
              <button
                type="button"
                onClick={() => setStatusFilter('ACTIVE')}
                className={`px-2 py-1 rounded-md text-[11px] font-medium transition-colors ${
                  statusFilter === 'ACTIVE' ? 'bg-emerald-50 text-emerald-700 font-bold shadow-xs' : 'text-slate-500 hover:text-emerald-700'
                }`}
              >
                Active
              </button>
              <button
                type="button"
                onClick={() => setStatusFilter('BLOCKED')}
                className={`px-2 py-1 rounded-md text-[11px] font-medium transition-colors ${
                  statusFilter === 'BLOCKED' ? 'bg-rose-50 text-rose-700 font-bold shadow-xs' : 'text-slate-500 hover:text-rose-700'
                }`}
              >
                Blocked
              </button>
            </div>
          </div>
        </div>
      </Card>

      {/* Main Students Table */}
      {isLoading ? (
        <LoadingSpinner message="Loading candidate records..." />
      ) : filteredStudents.length === 0 ? (
        <div className="p-10 text-center bg-white border border-slate-200 rounded-xl">
          <Users className="w-10 h-10 text-slate-300 mx-auto mb-2" />
          <p className="text-sm font-semibold text-slate-700">No students found</p>
          <p className="text-xs text-slate-400 mt-0.5">Try adjusting your filters or search keywords.</p>
        </div>
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden border border-slate-200 shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50/90 text-slate-700 font-semibold uppercase text-[10px] tracking-wider">
                <tr>
                  <th className="px-4 py-3">Student Details</th>
                  <th className="px-4 py-3">Program</th>
                  <th className="px-4 py-3">Department</th>
                  <th className="px-4 py-3">Research &amp; Advisor</th>
                  <th className="px-4 py-3">Account Status</th>
                  <th className="px-4 py-3">Allocation</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {filteredStudents.map((s) => {
                  const initials = s.full_name
                    .split(' ')
                    .map((n) => n[0])
                    .join('')
                    .slice(0, 2)
                    .toUpperCase();

                  return (
                    <tr key={s.id} className="hover:bg-slate-50/80 transition-colors">
                      {/* Identity */}
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-3">
                          <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs ${
                            s.degree_program === 'MTECH'
                              ? 'bg-indigo-100 text-indigo-700'
                              : 'bg-purple-100 text-purple-700'
                          }`}>
                            {initials}
                          </div>
                          <div>
                            <div className="font-semibold text-slate-900 leading-tight">{s.full_name}</div>
                            <div className="text-[11px] font-mono text-slate-500 mt-0.5">{s.registration_number}</div>
                            <div className="text-[10px] text-slate-400">{s.email}</div>
                          </div>
                        </div>
                      </td>

                      {/* Degree Program */}
                      <td className="px-4 py-3">
                        <Badge variant={s.degree_program === 'MTECH' ? 'info' : 'purple'} size="sm">
                          {s.degree_program === 'MTECH' ? 'M.Tech' : 'Ph.D.'}
                        </Badge>
                        <div className="text-[10px] text-slate-400 mt-1 font-mono">Cohort {s.enrollment_year}</div>
                      </td>

                      {/* Department */}
                      <td className="px-4 py-3 font-semibold text-slate-700">
                        <span className="px-2 py-0.5 bg-slate-100 text-slate-700 rounded text-[11px] font-mono">
                          {s.department_code}
                        </span>
                      </td>

                      {/* Research & Advisor */}
                      <td className="px-4 py-3">
                        <div className="text-slate-800 font-medium">{s.research_area || <span className="text-slate-400 italic">General</span>}</div>
                        <div className="text-[11px] text-slate-500 mt-0.5 flex items-center gap-1">
                          <span className="text-slate-400">Guide:</span>
                          <span className="font-medium">{s.guide_faculty_name || 'None Assigned'}</span>
                        </div>
                      </td>

                      {/* Login Status (Block / Unblock) */}
                      <td className="px-4 py-3">
                        {s.is_active ? (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                            Active
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium bg-rose-50 text-rose-700 border border-rose-200">
                            <span className="w-1.5 h-1.5 rounded-full bg-rose-500"></span>
                            Blocked
                          </span>
                        )}
                      </td>

                      {/* Allocation Eligibility */}
                      <td className="px-4 py-3">
                        {s.is_eligible ? (
                          <Badge variant="success" size="sm">Eligible</Badge>
                        ) : (
                          <Badge variant="warning" size="sm">Ineligible</Badge>
                        )}
                      </td>

                      {/* Actions: Edit, Block/Unblock, Delete */}
                      <td className="px-4 py-3 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          {/* Block / Unblock Toggle Button */}
                          <button
                            type="button"
                            onClick={() => handleToggleBlock(s)}
                            disabled={actionLoading}
                            className={`inline-flex items-center gap-1 px-2.5 py-1 text-xs font-semibold rounded-lg border transition-colors ${
                              s.is_active
                                ? 'bg-white border-amber-300 text-amber-700 hover:bg-amber-50'
                                : 'bg-emerald-50 border-emerald-300 text-emerald-700 hover:bg-emerald-100'
                            }`}
                            title={s.is_active ? 'Block student login access' : 'Unblock student account'}
                          >
                            {s.is_active ? (
                              <>
                                <Ban className="w-3 h-3 text-amber-600" />
                                <span>Block</span>
                              </>
                            ) : (
                              <>
                                <Unlock className="w-3 h-3 text-emerald-600" />
                                <span>Unblock</span>
                              </>
                            )}
                          </button>

                          {/* Edit Button */}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => openEditModal(s)}
                            icon={<Edit2 className="w-3.5 h-3.5" />}
                          >
                            Edit
                          </Button>

                          {/* Delete Button */}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => openDeleteModal(s)}
                            className="text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                            icon={<Trash2 className="w-3.5 h-3.5" />}
                          >
                            Delete
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* CREATE STUDENT MODAL */}
      <Modal
        isOpen={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        title="Add New Teaching Assistant"
        description="Register an M.Tech or Ph.D. candidate into the scheduling candidate pool"
        maxWidth="2xl"
      >
        <form onSubmit={handleCreateStudent} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Registration Number *
              </label>
              <input
                type="text"
                required
                placeholder="e.g., MT2026045 or PHD2026010"
                value={formData.registration_number}
                onChange={(e) => setFormData({ ...formData, registration_number: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500 font-mono uppercase"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Full Name *
              </label>
              <input
                type="text"
                required
                placeholder="Candidate Full Name"
                value={formData.full_name}
                onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Institutional Email *
              </label>
              <input
                type="email"
                required
                placeholder="student@univ.edu"
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Department *
              </label>
              <select
                required
                value={formData.department_id}
                onChange={(e) => setFormData({ ...formData, department_id: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Degree Program *
              </label>
              <select
                value={formData.degree_program}
                onChange={(e) => setFormData({ ...formData, degree_program: e.target.value as DegreeProgram })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500 font-semibold"
              >
                <option value="MTECH">M.Tech (1st-Year Labs &amp; C Programming)</option>
                <option value="PHD">Ph.D. (2nd, 3rd, 4th-Year Labs)</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Enrollment Cohort Year *
              </label>
              <input
                type="number"
                required
                value={formData.enrollment_year}
                onChange={(e) => setFormData({ ...formData, enrollment_year: Number(e.target.value) })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Guide Faculty Advisor (Optional)
              </label>
              <select
                value={formData.guide_faculty_id}
                onChange={(e) => setFormData({ ...formData, guide_faculty_id: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500"
              >
                <option value="">No advisor assigned</option>
                {faculty.map((f) => (
                  <option key={f.id} value={f.id}>{f.full_name} ({f.employee_id})</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Research Domain (Optional)
              </label>
              <input
                type="text"
                placeholder="e.g., Computer Vision, Systems, VLSI"
                value={formData.research_area}
                onChange={(e) => setFormData({ ...formData, research_area: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500"
              />
            </div>
          </div>

          <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold text-slate-800">Scheduling Eligibility</div>
              <div className="text-[11px] text-slate-500">Allow CP-SAT engine to include student in optimization passes</div>
            </div>
            <input
              type="checkbox"
              checked={formData.is_eligible}
              onChange={(e) => setFormData({ ...formData, is_eligible: e.target.checked })}
              className="w-4 h-4 text-brand-600 rounded border-slate-300"
            />
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={actionLoading}>
              {actionLoading ? 'Saving...' : 'Create Student'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* EDIT STUDENT MODAL */}
      <Modal
        isOpen={isEditOpen}
        onClose={() => setIsEditOpen(false)}
        title={`Edit Student: ${selectedStudent?.registration_number}`}
        description="Update profile details, guide advisor, active status and scheduling eligibility"
        maxWidth="2xl"
      >
        <form onSubmit={handleEditStudent} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name *</label>
              <input
                type="text"
                required
                value={formData.full_name}
                onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Department</label>
              <select
                value={formData.department_id}
                onChange={(e) => setFormData({ ...formData, department_id: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Degree Program</label>
              <select
                value={formData.degree_program}
                onChange={(e) => setFormData({ ...formData, degree_program: e.target.value as DegreeProgram })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
              >
                <option value="MTECH">M.Tech</option>
                <option value="PHD">Ph.D.</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Cohort Year</label>
              <input
                type="number"
                value={formData.enrollment_year}
                onChange={(e) => setFormData({ ...formData, enrollment_year: Number(e.target.value) })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Guide Faculty</label>
              <select
                value={formData.guide_faculty_id}
                onChange={(e) => setFormData({ ...formData, guide_faculty_id: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
              >
                <option value="">No advisor</option>
                {faculty.map((f) => (
                  <option key={f.id} value={f.id}>{f.full_name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Research Domain</label>
              <input
                type="text"
                value={formData.research_area}
                onChange={(e) => setFormData({ ...formData, research_area: e.target.value })}
                className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
              />
            </div>
          </div>

          <div className="space-y-2 pt-2 border-t border-slate-100">
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold text-slate-800">Account Access (Login Active)</div>
                <div className="text-[11px] text-slate-500">Uncheck to block this student from logging into the portal</div>
              </div>
              <input
                type="checkbox"
                checked={formData.is_active}
                onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                className="w-4 h-4 text-brand-600 rounded border-slate-300"
              />
            </div>

            <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold text-slate-800">CP-SAT Scheduling Eligibility</div>
                <div className="text-[11px] text-slate-500">Uncheck to exclude student from laboratory allocations</div>
              </div>
              <input
                type="checkbox"
                checked={formData.is_eligible}
                onChange={(e) => setFormData({ ...formData, is_eligible: e.target.checked })}
                className="w-4 h-4 text-brand-600 rounded border-slate-300"
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setIsEditOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={actionLoading}>
              {actionLoading ? 'Updating...' : 'Save Changes'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* DELETE / DEACTIVATE CONFIRMATION MODAL */}
      <Modal
        isOpen={isDeleteOpen}
        onClose={() => setIsDeleteOpen(false)}
        title="Delete or Deactivate Student"
        description="Safely manage candidate removal while preserving timetable audit history"
        maxWidth="md"
      >
        <div className="space-y-3">
          <p className="text-xs text-slate-600">
            Are you sure you want to remove student <strong className="text-slate-900">{selectedStudent?.full_name} ({selectedStudent?.registration_number})</strong>?
          </p>
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
            <strong>Referential Integrity Policy:</strong> If this student has assigned timetable records in generated schedules, the system will block their login access and mark them inactive rather than corrupting historical schedules.
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setIsDeleteOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              size="sm"
              onClick={() => handleDeleteStudent(true)}
              disabled={actionLoading}
            >
              {actionLoading ? 'Processing...' : 'Confirm Delete / Block'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
