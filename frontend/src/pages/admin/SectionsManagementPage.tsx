import React, { useEffect, useState } from 'react';
import { adminApi } from '../../api/admin';
import { BTechSection, Department, ApiError } from '../../types';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Modal } from '../../components/common/Modal';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { Layers, Plus, Edit2, Trash2 } from 'lucide-react';

export const SectionsManagementPage: React.FC = () => {
  const [sections, setSections] = useState<BTechSection[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [isDeleteOpen, setIsDeleteOpen] = useState(false);
  const [selectedSection, setSelectedSection] = useState<BTechSection | null>(null);

  const [formData, setFormData] = useState({
    academic_year: new Date().getFullYear(),
    department_id: '',
    btech_year: 1,
    section_name: '',
  });

  const loadData = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const [secData, deptData] = await Promise.all([
        adminApi.listSections(),
        adminApi.listDepartments(),
      ]);
      setSections(secData);
      setDepartments(deptData);
      if (deptData.length > 0 && !formData.department_id) {
        setFormData((prev) => ({ ...prev, department_id: deptData[0].id }));
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load sections.');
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
      await adminApi.createSection({
        academic_year: Number(formData.academic_year),
        department_id: formData.department_id,
        btech_year: Number(formData.btech_year),
        section_name: formData.section_name.toUpperCase(),
      });
      setSuccess(`Section ${formData.section_name} created successfully.`);
      setIsCreateOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to create section.');
    }
  };

  const handleEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSection) return;
    try {
      setError(null);
      await adminApi.updateSection(selectedSection.id, {
        academic_year: Number(formData.academic_year),
        department_id: formData.department_id,
        btech_year: Number(formData.btech_year),
        section_name: formData.section_name.toUpperCase(),
      });
      setSuccess(`Section ${formData.section_name} updated successfully.`);
      setIsEditOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to update section.');
    }
  };

  const handleDelete = async () => {
    if (!selectedSection) return;
    try {
      setError(null);
      const res = await adminApi.deleteSection(selectedSection.id);
      setSuccess(res.message || `Section ${selectedSection.section_name} deleted successfully.`);
      setIsDeleteOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Cannot delete section: referenced by lab sessions.');
      setIsDeleteOpen(false);
    }
  };

  const openEditModal = (s: BTechSection) => {
    setSelectedSection(s);
    setFormData({
      academic_year: s.academic_year,
      department_id: s.department_id,
      btech_year: s.btech_year,
      section_name: s.section_name,
    });
    setIsEditOpen(true);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">B.Tech Cohort Sections</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Student cohort sections across department and curricular year levels
          </p>
        </div>

        <Button
          variant="primary"
          size="sm"
          onClick={() => {
            setFormData({
              academic_year: new Date().getFullYear(),
              department_id: departments[0]?.id || '',
              btech_year: 1,
              section_name: '',
            });
            setIsCreateOpen(true);
          }}
          icon={<Plus className="w-4 h-4" />}
        >
          Add B.Tech Section
        </Button>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert type="success" onClose={() => setSuccess(null)}>{success}</Alert>}

      {isLoading ? (
        <LoadingSpinner message="Loading B.Tech sections..." />
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-700 font-semibold">
              <tr>
                <th className="px-4 py-3">Academic Year</th>
                <th className="px-4 py-3">Section Name</th>
                <th className="px-4 py-3">Cohort Year</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {sections.map((s) => (
                <tr key={s.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-4 py-3 font-semibold text-slate-900">{s.academic_year}</td>
                  <td className="px-4 py-3 font-bold text-brand-700">{s.section_name}</td>
                  <td className="px-4 py-3">
                    <Badge variant="neutral">Year {s.btech_year}</Badge>
                  </td>
                  <td className="px-4 py-3 font-medium text-slate-700">{s.department_code}</td>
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
                        setSelectedSection(s);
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
      <Modal isOpen={isCreateOpen} onClose={() => setIsCreateOpen(false)} title="Add B.Tech Section">
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Academic Year *
              </label>
              <input
                type="number"
                min={2020}
                max={2050}
                required
                value={formData.academic_year}
                onChange={(e) => setFormData({ ...formData, academic_year: Number(e.target.value) })}
                className="w-full text-xs border border-slate-300 rounded-lg p-2"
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

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                B.Tech Year *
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

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Section Name *
              </label>
              <input
                type="text"
                required
                value={formData.section_name}
                onChange={(e) => setFormData({ ...formData, section_name: e.target.value.toUpperCase() })}
                placeholder="Section A or CS-A"
                className="w-full text-xs border border-slate-300 rounded-lg p-2 font-mono uppercase"
              />
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-4 border-t border-slate-100">
            <Button type="button" variant="outline" size="sm" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm">
              Create Section
            </Button>
          </div>
        </form>
      </Modal>

      {/* Edit Modal */}
      <Modal
        isOpen={isEditOpen}
        onClose={() => setIsEditOpen(false)}
        title={`Edit Section: ${selectedSection?.section_name}`}
      >
        <form onSubmit={handleEdit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Academic Year
              </label>
              <input
                type="number"
                min={2020}
                max={2050}
                required
                value={formData.academic_year}
                onChange={(e) => setFormData({ ...formData, academic_year: Number(e.target.value) })}
                className="w-full text-xs border border-slate-300 rounded-lg p-2"
              />
            </div>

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
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                B.Tech Year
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

            <div>
              <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
                Section Name
              </label>
              <input
                type="text"
                required
                value={formData.section_name}
                onChange={(e) => setFormData({ ...formData, section_name: e.target.value.toUpperCase() })}
                className="w-full text-xs border border-slate-300 rounded-lg p-2 font-mono uppercase"
              />
            </div>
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
        title="Delete B.Tech Section"
        maxWidth="md"
      >
        <div className="space-y-3">
          <p className="text-xs text-slate-600">
            Are you sure you want to delete section{' '}
            <strong className="text-slate-900">{selectedSection?.section_name}</strong>?
          </p>
          <Alert type="warning">
            Sections with associated lab sessions cannot be deleted and will trigger a <strong>409 Conflict</strong>.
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

