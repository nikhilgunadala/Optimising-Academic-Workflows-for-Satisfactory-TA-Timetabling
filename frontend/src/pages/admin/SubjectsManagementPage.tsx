import React, { useEffect, useState } from 'react';
import { adminApi } from '../../api/admin';
import { Subject, Department, ApiError } from '../../types';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Modal } from '../../components/common/Modal';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { BookOpen, Plus, Edit2, Trash2, Search } from 'lucide-react';

export const SubjectsManagementPage: React.FC = () => {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [searchTerm, setSearchTerm] = useState('');
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [isDeleteOpen, setIsDeleteOpen] = useState(false);
  const [selectedSubj, setSelectedSubj] = useState<Subject | null>(null);

  const [formData, setFormData] = useState({
    code: '',
    name: '',
    department_id: '',
    btech_year: 1,
    is_c_programming: false,
  });

  const loadData = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const [subs, depts] = await Promise.all([
        adminApi.listSubjects(),
        adminApi.listDepartments(),
      ]);
      setSubjects(subs);
      setDepartments(depts);
      if (depts.length > 0 && !formData.department_id) {
        setFormData((prev) => ({ ...prev, department_id: depts[0].id }));
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load subjects.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setError(null);
      await adminApi.createSubject({
        code: formData.code.toUpperCase(),
        name: formData.name,
        department_id: formData.department_id,
        btech_year: Number(formData.btech_year),
        is_c_programming: formData.is_c_programming,
      });
      setSuccess(`Subject ${formData.code} created successfully.`);
      setIsCreateOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to create subject.');
    }
  };

  const handleEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSubj) return;
    try {
      setError(null);
      await adminApi.updateSubject(selectedSubj.id, {
        name: formData.name,
        department_id: formData.department_id,
        btech_year: Number(formData.btech_year),
        is_c_programming: formData.is_c_programming,
      });
      setSuccess(`Subject ${selectedSubj.code} updated successfully.`);
      setIsEditOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to update subject.');
    }
  };

  const handleDelete = async () => {
    if (!selectedSubj) return;
    try {
      setError(null);
      const res = await adminApi.deleteSubject(selectedSubj.id);
      setSuccess(res.message || `Subject ${selectedSubj.code} deleted successfully.`);
      setIsDeleteOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Cannot delete subject: referenced by sessions or preferences.');
      setIsDeleteOpen(false);
    }
  };

  const openEditModal = (s: Subject) => {
    setSelectedSubj(s);
    setFormData({
      code: s.code,
      name: s.name,
      department_id: s.department_id,
      btech_year: s.btech_year,
      is_c_programming: s.is_c_programming,
    });
    setIsEditOpen(true);
  };

  const filtered = subjects.filter(
    (s) =>
      s.code.toLowerCase().includes(searchTerm.toLowerCase()) ||
      s.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      s.department_code.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Laboratory Subjects</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Curriculum subjects and course degree eligibility definitions
          </p>
        </div>

        <Button
          variant="primary"
          size="sm"
          onClick={() => {
            setFormData({
              code: '',
              name: '',
              department_id: departments[0]?.id || '',
              btech_year: 1,
              is_c_programming: false,
            });
            setIsCreateOpen(true);
          }}
          icon={<Plus className="w-4 h-4" />}
        >
          Add Lab Subject
        </Button>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert type="success" onClose={() => setSuccess(null)}>{success}</Alert>}

      <Card bodyClassName="p-4">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search subjects by code, name, or department..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 text-xs border border-slate-300 rounded-lg"
          />
        </div>
      </Card>

      {isLoading ? (
        <LoadingSpinner message="Loading laboratory subjects..." />
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-700 font-semibold">
              <tr>
                <th className="px-4 py-3">Subject Code</th>
                <th className="px-4 py-3">Subject Name</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">B.Tech Standing Year</th>
                <th className="px-4 py-3">C-Programming Flag</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((s) => (
                <tr key={s.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-4 py-3 font-mono font-bold text-slate-900">{s.code}</td>
                  <td className="px-4 py-3 font-medium text-slate-800">{s.name}</td>
                  <td className="px-4 py-3 text-slate-600">{s.department_code}</td>
                  <td className="px-4 py-3">
                    <Badge variant="neutral">Year {s.btech_year}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    {s.is_c_programming ? (
                      <Badge variant="purple">C Programming (M.Tech Eligible)</Badge>
                    ) : (
                      <span className="text-slate-400 text-xs">No</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right space-x-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => openEditModal(s)}
                      icon={<Edit2 className="w-3.5 h-3.5" />}
                    >
                      Edit
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => {
                        setSelectedSubj(s);
                        setIsDeleteOpen(true);
                      }}
                      className="text-rose-600 hover:bg-rose-50"
                      icon={<Trash2 className="w-3.5 h-3.5" />}
                    >
                      Delete
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {/* Create Modal */}
      <Modal
        isOpen={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        title="Add Laboratory Subject"
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Subject Code *
              </label>
              <input
                type="text"
                required
                value={formData.code}
                onChange={(e) => setFormData({ ...formData, code: e.target.value.toUpperCase() })}
                placeholder="CS101L"
                className="w-full text-xs border border-slate-300 rounded-lg p-2 font-mono uppercase"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Department *
              </label>
              <select
                value={formData.department_id}
                onChange={(e) => setFormData({ ...formData, department_id: e.target.value })}
                className="w-full text-xs border border-slate-300 rounded-lg p-2 bg-white"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.code} - {d.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Subject Name *
            </label>
            <input
              type="text"
              required
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              placeholder="Programming and Data Structures Lab"
              className="w-full text-xs border border-slate-300 rounded-lg p-2"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              B.Tech Curriculum Year (1 to 4) *
            </label>
            <select
              value={formData.btech_year}
              onChange={(e) => setFormData({ ...formData, btech_year: Number(e.target.value) })}
              className="w-full text-xs border border-slate-300 rounded-lg p-2 bg-white"
            >
              <option value={1}>1st Year (M.Tech eligible if C-Programming)</option>
              <option value={2}>2nd Year (Ph.D. eligible)</option>
              <option value={3}>3rd Year (Ph.D. eligible)</option>
              <option value={4}>4th Year (Ph.D. eligible)</option>
            </select>
          </div>

          <div className="flex items-center gap-2 pt-2">
            <input
              type="checkbox"
              id="is_c_prog"
              checked={formData.is_c_programming}
              onChange={(e) => setFormData({ ...formData, is_c_programming: e.target.checked })}
              className="rounded text-brand-600 focus:ring-brand-500"
            />
            <label htmlFor="is_c_prog" className="text-xs font-medium text-slate-700">
              Is C-Programming Lab (Permits M.Tech Teaching Assistants)
            </label>
          </div>

          <div className="flex justify-end gap-2 pt-4 border-t border-slate-100">
            <Button type="button" variant="outline" size="sm" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm">
              Create Subject
            </Button>
          </div>
        </form>
      </Modal>

      {/* Edit Modal */}
      <Modal
        isOpen={isEditOpen}
        onClose={() => setIsEditOpen(false)}
        title={`Edit Subject: ${selectedSubj?.code}`}
      >
        <form onSubmit={handleEdit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Subject Name
            </label>
            <input
              type="text"
              required
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              className="w-full text-xs border border-slate-300 rounded-lg p-2"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Department
              </label>
              <select
                value={formData.department_id}
                onChange={(e) => setFormData({ ...formData, department_id: e.target.value })}
                className="w-full text-xs border border-slate-300 rounded-lg p-2 bg-white"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.code} - {d.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Curriculum Year
              </label>
              <select
                value={formData.btech_year}
                onChange={(e) => setFormData({ ...formData, btech_year: Number(e.target.value) })}
                className="w-full text-xs border border-slate-300 rounded-lg p-2 bg-white"
              >
                <option value={1}>1st Year</option>
                <option value={2}>2nd Year</option>
                <option value={3}>3rd Year</option>
                <option value={4}>4th Year</option>
              </select>
            </div>
          </div>

          <div className="flex items-center gap-2 pt-2">
            <input
              type="checkbox"
              id="edit_is_c_prog"
              checked={formData.is_c_programming}
              onChange={(e) => setFormData({ ...formData, is_c_programming: e.target.checked })}
              className="rounded text-brand-600 focus:ring-brand-500"
            />
            <label htmlFor="edit_is_c_prog" className="text-xs font-medium text-slate-700">
              Is C-Programming Lab
            </label>
          </div>

          <div className="flex justify-end gap-2 pt-4 border-t border-slate-100">
            <Button type="button" variant="outline" size="sm" onClick={() => setIsEditOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm">
              Save Changes
            </Button>
          </div>
        </form>
      </Modal>

      {/* Delete Modal */}
      <Modal
        isOpen={isDeleteOpen}
        onClose={() => setIsDeleteOpen(false)}
        title="Delete Subject"
        maxWidth="md"
      >
        <div className="space-y-3">
          <p className="text-xs text-slate-600">
            Are you sure you want to delete subject{' '}
            <strong className="text-slate-900">{selectedSubj?.code} ({selectedSubj?.name})</strong>?
          </p>
          <Alert type="warning">
            Under the safe deletion rule, subjects referenced by fixed lab sessions or student preferences
            cannot be deleted and will return a <strong>409 Conflict</strong>.
          </Alert>
          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="outline" size="sm" onClick={() => setIsDeleteOpen(false)}>
              Cancel
            </Button>
            <Button variant="danger" size="sm" onClick={handleDelete}>
              Confirm Deletion
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
};

