import React, { useEffect, useState, useMemo } from 'react';
import { adminApi } from '../../api/admin';
import { Faculty, Department, ApiError } from '../../types';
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
  GraduationCap,
  Building2,
  ShieldCheck,
  ShieldAlert,
  RefreshCw,
  Ban,
  Unlock,
  Tag,
} from 'lucide-react';

export const FacultyManagementPage: React.FC = () => {
  const [faculty, setFaculty] = useState<Faculty[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'ACTIVE' | 'BLOCKED'>('ALL');
  const [deptFilter, setDeptFilter] = useState<string>('ALL');

  // Modals
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [isDeleteOpen, setIsDeleteOpen] = useState(false);
  const [selectedFaculty, setSelectedFaculty] = useState<Faculty | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  // Form states
  const [formData, setFormData] = useState({
    employee_id: '',
    full_name: '',
    email: '',
    department_id: '',
    designation: 'Assistant Professor',
    research_areas: '',
    is_active: true,
  });

  const loadData = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const [facData, deptData] = await Promise.all([
        adminApi.listFaculty(),
        adminApi.listDepartments(),
      ]);
      setFaculty(facData);
      setDepartments(deptData);
      if (deptData.length > 0 && !formData.department_id) {
        setFormData((prev) => ({ ...prev, department_id: deptData[0].id }));
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load faculty directory.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Filtered dataset
  const filteredFaculty = useMemo(() => {
    return faculty.filter((f) => {
      const term = searchTerm.toLowerCase();
      const matchesSearch =
        f.full_name.toLowerCase().includes(term) ||
        f.employee_id.toLowerCase().includes(term) ||
        f.email.toLowerCase().includes(term) ||
        f.research_areas.some((ra) => ra.toLowerCase().includes(term));

      const matchesStatus =
        statusFilter === 'ALL' ||
        (statusFilter === 'ACTIVE' && f.is_active) ||
        (statusFilter === 'BLOCKED' && !f.is_active);
      const matchesDept = deptFilter === 'ALL' || f.department_id === deptFilter;

      return matchesSearch && matchesStatus && matchesDept;
    });
  }, [faculty, searchTerm, statusFilter, deptFilter]);

  // Top KPIs
  const stats = useMemo(() => {
    const total = faculty.length;
    const active = faculty.filter((f) => f.is_active).length;
    const blocked = faculty.filter((f) => !f.is_active).length;
    const uniqueDepts = new Set(faculty.map((f) => f.department_id)).size;
    return { total, active, blocked, uniqueDepts };
  }, [faculty]);

  // 1. CREATE FACULTY
  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setActionLoading(true);
      setError(null);
      const areas = formData.research_areas
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      await adminApi.createFaculty({
        employee_id: formData.employee_id.trim().toUpperCase(),
        full_name: formData.full_name.trim(),
        email: formData.email.trim().toLowerCase(),
        department_id: formData.department_id,
        designation: formData.designation || 'Assistant Professor',
        research_areas: areas,
      });
      setSuccess(`Faculty ${formData.employee_id.toUpperCase()} registered successfully.`);
      setIsCreateOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to create faculty member.');
    } finally {
      setActionLoading(false);
    }
  };

  // 2. EDIT FACULTY
  const handleEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFaculty) return;
    try {
      setActionLoading(true);
      setError(null);
      const areas = formData.research_areas
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      await adminApi.updateFaculty(selectedFaculty.id, {
        full_name: formData.full_name.trim(),
        email: formData.email.trim().toLowerCase(),
        department_id: formData.department_id,
        designation: formData.designation,
        is_active: formData.is_active,
        research_areas: areas,
      });
      setSuccess(`Faculty ${selectedFaculty.employee_id} profile updated.`);
      setIsEditOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to update faculty member.');
    } finally {
      setActionLoading(false);
    }
  };

  // 3. BLOCK / UNBLOCK TOGGLE
  const handleToggleBlock = async (fac: Faculty) => {
    const nextActive = !fac.is_active;
    const actionLabel = nextActive ? 'Unblock' : 'Block';
    try {
      setActionLoading(true);
      setError(null);
      await adminApi.updateFaculty(fac.id, {
        is_active: nextActive,
      });
      setSuccess(`Faculty ${fac.employee_id} has been ${actionLabel.toLowerCase()}ed.`);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || `Failed to ${actionLabel.toLowerCase()} faculty member.`);
    } finally {
      setActionLoading(false);
    }
  };

  // 4. DELETE / DEACTIVATE FACULTY
  const handleDelete = async (hardDelete: boolean = false) => {
    if (!selectedFaculty) return;
    try {
      setActionLoading(true);
      setError(null);
      const res = await adminApi.deactivateFaculty(selectedFaculty.id, hardDelete);
      setSuccess(res.message || `Faculty ${selectedFaculty.employee_id} processed.`);
      setIsDeleteOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to delete faculty member.');
    } finally {
      setActionLoading(false);
    }
  };

  const openEditModal = (f: Faculty) => {
    setSelectedFaculty(f);
    setFormData({
      employee_id: f.employee_id,
      full_name: f.full_name,
      email: f.email,
      department_id: f.department_id,
      designation: f.designation || 'Assistant Professor',
      research_areas: f.research_areas.join(', '),
      is_active: f.is_active,
    });
    setIsEditOpen(true);
  };

  const openDeleteModal = (f: Faculty) => {
    setSelectedFaculty(f);
    setIsDeleteOpen(true);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">Faculty Directory &amp; Advisors</h2>
            <Badge variant="purple" size="sm">Admin Portal</Badge>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Manage academic advisors, lab instructors, research alignments and active status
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
                employee_id: '',
                full_name: '',
                email: '',
                department_id: departments[0]?.id || '',
                designation: 'Assistant Professor',
                research_areas: '',
                is_active: true,
              });
              setIsCreateOpen(true);
            }}
            icon={<UserPlus className="w-4 h-4" />}
          >
            Add Faculty Member
          </Button>
        </div>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert type="success" onClose={() => setSuccess(null)}>{success}</Alert>}

      {/* Top KPI Stat Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-purple">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Total Faculty</span>
            <GraduationCap className="w-4 h-4 text-brand-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-slate-900">{stats.total}</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-blue">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Departments</span>
            <Building2 className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-indigo-600">{stats.uniqueDepts}</div>
          <div className="text-[10px] text-slate-400">Academic Units</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-emerald">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Active Status</span>
            <ShieldCheck className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-emerald-600">{stats.active}</div>
          <div className="text-[10px] text-emerald-600 font-medium">Eligible for Allocation</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-rose">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Blocked / Inactive</span>
            <ShieldAlert className="w-4 h-4 text-rose-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-rose-600">{stats.blocked}</div>
          <div className="text-[10px] text-rose-500 font-medium">Inactive in System</div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <Card bodyClassName="p-3.5">
        <div className="flex flex-col md:flex-row gap-3 items-center justify-between">
          <div className="relative w-full md:w-80">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search by faculty name, employee ID, email..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2 w-full md:w-auto">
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

      {/* Main Faculty Table */}
      {isLoading ? (
        <LoadingSpinner message="Querying faculty records..." />
      ) : filteredFaculty.length === 0 ? (
        <div className="p-10 text-center bg-white border border-slate-200 rounded-xl">
          <GraduationCap className="w-10 h-10 text-slate-300 mx-auto mb-2" />
          <p className="text-sm font-semibold text-slate-700">No faculty members found</p>
          <p className="text-xs text-slate-400 mt-0.5">Try adjusting your filters or search keywords.</p>
        </div>
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden border border-slate-200 shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50/90 text-slate-700 font-semibold uppercase text-[10px] tracking-wider">
                <tr>
                  <th className="px-4 py-3">Faculty Member</th>
                  <th className="px-4 py-3">Department</th>
                  <th className="px-4 py-3">Research Domains</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {filteredFaculty.map((f) => {
                  return (
                    <tr key={f.id} className="hover:bg-slate-50/80 transition-colors">
                      {/* Name & ID */}
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full bg-slate-100 text-slate-700 flex items-center justify-center font-bold text-xs border border-slate-200">
                            {f.full_name.slice(0, 2).toUpperCase()}
                          </div>
                          <div>
                            <div className="font-semibold text-slate-900 leading-tight">{f.full_name}</div>
                            <div className="text-[11px] font-mono text-slate-500 mt-0.5">{f.employee_id}</div>
                            <div className="text-[10px] text-slate-400">{f.email}</div>
                          </div>
                        </div>
                      </td>

                      {/* Department */}
                      <td className="px-4 py-3 font-semibold text-slate-700">
                        <span className="px-2 py-0.5 bg-slate-100 text-slate-700 rounded text-[11px] font-mono">
                          {f.department_code}
                        </span>
                      </td>

                      {/* Research Areas */}
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1 max-w-sm">
                          {f.research_areas.length > 0 ? (
                            f.research_areas.map((ra, idx) => (
                              <Badge key={idx} variant="info" size="sm">
                                {ra}
                              </Badge>
                            ))
                          ) : (
                            <span className="text-slate-400 italic">None specified</span>
                          )}
                        </div>
                      </td>

                      {/* Status */}
                      <td className="px-4 py-3">
                        {f.is_active ? (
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

                      {/* Actions */}
                      <td className="px-4 py-3 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          {/* Block / Unblock Toggle */}
                          <button
                            type="button"
                            onClick={() => handleToggleBlock(f)}
                            disabled={actionLoading}
                            className={`inline-flex items-center gap-1 px-2.5 py-1 text-xs font-semibold rounded-lg border transition-colors ${
                              f.is_active
                                ? 'bg-white border-amber-300 text-amber-700 hover:bg-amber-50'
                                : 'bg-emerald-50 border-emerald-300 text-emerald-700 hover:bg-emerald-100'
                            }`}
                            title={f.is_active ? 'Block faculty member' : 'Unblock faculty member'}
                          >
                            {f.is_active ? (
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

                          {/* Edit */}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => openEditModal(f)}
                            icon={<Edit2 className="w-3.5 h-3.5" />}
                          >
                            Edit
                          </Button>

                          {/* Delete */}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => openDeleteModal(f)}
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

      {/* CREATE FACULTY MODAL */}
      <Modal
        isOpen={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        title="Add Faculty Member"
        description="Register an academic instructor or advisor in the university registry"
        maxWidth="xl"
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Employee ID *
              </label>
              <input
                type="text"
                required
                placeholder="e.g., FAC001 or EMP-CS-24"
                value={formData.employee_id}
                onChange={(e) => setFormData({ ...formData, employee_id: e.target.value })}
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
                placeholder="Prof. / Dr. Full Name"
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
                placeholder="faculty@univ.edu"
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
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Research Domains (Comma Separated)
            </label>
            <input
              type="text"
              placeholder="e.g., Computer Vision, Deep Learning, Software Engineering"
              value={formData.research_areas}
              onChange={(e) => setFormData({ ...formData, research_areas: e.target.value })}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg focus:ring-brand-500"
            />
            <p className="text-[10px] text-slate-400 mt-1">
              Used by Pass 3 to maximize TA research-domain matching for laboratory sessions.
            </p>
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={actionLoading}>
              {actionLoading ? 'Saving...' : 'Register Faculty'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* EDIT FACULTY MODAL */}
      <Modal
        isOpen={isEditOpen}
        onClose={() => setIsEditOpen(false)}
        title={`Edit Faculty: ${selectedFaculty?.employee_id}`}
        description="Update contact information, department assignment, and research domains"
        maxWidth="xl"
      >
        <form onSubmit={handleEdit} className="space-y-4">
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
              <label className="block text-xs font-semibold text-slate-700 mb-1">Email *</label>
              <input
                type="email"
                required
                value={formData.email}
                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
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
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Research Domains (Comma Separated)
            </label>
            <input
              type="text"
              value={formData.research_areas}
              onChange={(e) => setFormData({ ...formData, research_areas: e.target.value })}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
          </div>

          <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold text-slate-800">Active Status</div>
              <div className="text-[11px] text-slate-500">Uncheck to mark faculty as blocked or on leave</div>
            </div>
            <input
              type="checkbox"
              checked={formData.is_active}
              onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
              className="w-4 h-4 text-brand-600 rounded border-slate-300"
            />
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setIsEditOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={actionLoading}>
              {actionLoading ? 'Saving...' : 'Update Faculty'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* DELETE / DEACTIVATE CONFIRMATION MODAL */}
      <Modal
        isOpen={isDeleteOpen}
        onClose={() => setIsDeleteOpen(false)}
        title="Delete or Deactivate Faculty Member"
        description="Safely manage faculty removal while preserving timetable integrity"
        maxWidth="md"
      >
        <div className="space-y-3">
          <p className="text-xs text-slate-600">
            Are you sure you want to remove <strong className="text-slate-900">{selectedFaculty?.full_name} ({selectedFaculty?.employee_id})</strong>?
          </p>
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
            <strong>Referential Integrity Policy:</strong> If this faculty member has scheduled B.Tech lab sessions or advised students, the system will mark them as Blocked/Inactive rather than corrupting timetable relationships.
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setIsDeleteOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              size="sm"
              onClick={() => handleDelete(true)}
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
