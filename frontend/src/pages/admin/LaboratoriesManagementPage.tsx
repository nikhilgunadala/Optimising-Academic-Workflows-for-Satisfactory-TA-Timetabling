import React, { useEffect, useState, useMemo } from 'react';
import { adminApi } from '../../api/admin';
import { Laboratory, ApiError } from '../../types';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Modal } from '../../components/common/Modal';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  FlaskConical,
  Plus,
  Edit2,
  Trash2,
  Search,
  Building,
  Monitor,
  ShieldCheck,
  ShieldAlert,
  RefreshCw,
} from 'lucide-react';

export const LaboratoriesManagementPage: React.FC = () => {
  const [laboratories, setLaboratories] = useState<Laboratory[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'OPERATIONAL' | 'MAINTENANCE'>('ALL');

  // Modals
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [isDeleteOpen, setIsDeleteOpen] = useState(false);
  const [selectedLab, setSelectedLab] = useState<Laboratory | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  const [formData, setFormData] = useState({
    room_number: '',
    building: '',
    workstation_capacity: 40,
    is_operational: true,
  });

  const loadData = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await adminApi.listLaboratories();
      setLaboratories(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load laboratories.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Filtered dataset
  const filteredLabs = useMemo(() => {
    return laboratories.filter((l) => {
      const term = searchTerm.toLowerCase();
      const matchesSearch =
        l.room_number.toLowerCase().includes(term) ||
        l.building.toLowerCase().includes(term);

      const matchesStatus =
        statusFilter === 'ALL' ||
        (statusFilter === 'OPERATIONAL' && l.is_operational) ||
        (statusFilter === 'MAINTENANCE' && !l.is_operational);

      return matchesSearch && matchesStatus;
    });
  }, [laboratories, searchTerm, statusFilter]);

  // KPIs
  const stats = useMemo(() => {
    const total = laboratories.length;
    const operational = laboratories.filter((l) => l.is_operational).length;
    const maintenance = total - operational;
    const totalCapacity = laboratories.reduce((sum, l) => sum + (l.workstation_capacity || 0), 0);
    return { total, operational, maintenance, totalCapacity };
  }, [laboratories]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setActionLoading(true);
      setError(null);
      await adminApi.createLaboratory({
        room_number: formData.room_number.trim().toUpperCase(),
        building: formData.building.trim(),
        workstation_capacity: Number(formData.workstation_capacity),
      });
      setSuccess(`Laboratory ${formData.room_number.toUpperCase()} registered successfully.`);
      setIsCreateOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to create laboratory room.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedLab) return;
    try {
      setActionLoading(true);
      setError(null);
      await adminApi.updateLaboratory(selectedLab.id, {
        room_number: formData.room_number.trim().toUpperCase(),
        building: formData.building.trim(),
        workstation_capacity: Number(formData.workstation_capacity),
        is_operational: formData.is_operational,
      });
      setSuccess(`Laboratory ${formData.room_number.toUpperCase()} updated successfully.`);
      setIsEditOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to update laboratory room.');
    } finally {
      setActionLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedLab) return;
    try {
      setActionLoading(true);
      setError(null);
      const res = await adminApi.deleteLaboratory(selectedLab.id);
      setSuccess(res.message || `Laboratory ${selectedLab.room_number} deleted successfully.`);
      setIsDeleteOpen(false);
      await loadData();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Cannot delete laboratory: referenced by existing lab sessions.');
      setIsDeleteOpen(false);
    } finally {
      setActionLoading(false);
    }
  };

  const openEditModal = (l: Laboratory) => {
    setSelectedLab(l);
    setFormData({
      room_number: l.room_number,
      building: l.building,
      workstation_capacity: l.workstation_capacity,
      is_operational: l.is_operational,
    });
    setIsEditOpen(true);
  };

  const openDeleteModal = (l: Laboratory) => {
    setSelectedLab(l);
    setIsDeleteOpen(true);
  };

  return (
    <div className="space-y-6">
      {/* Header with Neo Badge */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
              <span>Laboratory Infrastructure</span>
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold bg-cyan-50 text-cyan-700 border border-cyan-300 shadow-neon-cyan">
                {stats.total} Venues Active
              </span>
            </h2>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Manage academic laboratory rooms, workstation capacities, and scheduling operational readiness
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
                room_number: '',
                building: '',
                workstation_capacity: 40,
                is_operational: true,
              });
              setIsCreateOpen(true);
            }}
            icon={<Plus className="w-4 h-4" />}
            className="bg-gradient-to-r from-cyan-600 to-indigo-600 shadow-neon-cyan"
          >
            Add Laboratory Room
          </Button>
        </div>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert type="success" onClose={() => setSuccess(null)}>{success}</Alert>}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-cyan">
          <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase">
            <span>Total Labs</span>
            <FlaskConical className="w-4 h-4 text-cyan-600" />
          </div>
          <div className="text-2xl font-black text-slate-900 mt-1">{stats.total}</div>
          <div className="text-[10px] text-slate-400">Laboratory Venues</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-emerald">
          <div className="flex items-center justify-between text-[11px] font-bold text-emerald-600 uppercase">
            <span>Operational</span>
            <ShieldCheck className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-black text-emerald-600 mt-1">{stats.operational}</div>
          <div className="text-[10px] text-emerald-600 font-medium">Ready for allocation</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-rose">
          <div className="flex items-center justify-between text-[11px] font-bold text-rose-500 uppercase">
            <span>Maintenance</span>
            <ShieldAlert className="w-4 h-4 text-rose-500" />
          </div>
          <div className="text-2xl font-black text-rose-600 mt-1">{stats.maintenance}</div>
          <div className="text-[10px] text-slate-400">Offline venues</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-blue">
          <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase">
            <span>Total Capacity</span>
            <Monitor className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="text-2xl font-black text-indigo-600 mt-1">{stats.totalCapacity}</div>
          <div className="text-[10px] text-slate-400">Workstation Seats</div>
        </div>
      </div>

      {/* Search and Filter */}
      <Card bodyClassName="p-3.5">
        <div className="flex flex-col sm:flex-row gap-3 items-center justify-between">
          <div className="relative w-full sm:w-80">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search by room number or building..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-cyan-500/20 focus:border-cyan-500"
            />
          </div>

          <div className="flex items-center gap-1 bg-slate-100 p-0.5 rounded-lg text-xs">
            <button
              type="button"
              onClick={() => setStatusFilter('ALL')}
              className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-colors ${
                statusFilter === 'ALL' ? 'bg-white shadow-xs text-slate-900 font-bold' : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              All
            </button>
            <button
              type="button"
              onClick={() => setStatusFilter('OPERATIONAL')}
              className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-colors ${
                statusFilter === 'OPERATIONAL' ? 'bg-emerald-50 text-emerald-700 font-bold shadow-xs' : 'text-slate-500 hover:text-emerald-700'
              }`}
            >
              Operational
            </button>
            <button
              type="button"
              onClick={() => setStatusFilter('MAINTENANCE')}
              className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-colors ${
                statusFilter === 'MAINTENANCE' ? 'bg-rose-50 text-rose-700 font-bold shadow-xs' : 'text-slate-500 hover:text-rose-700'
              }`}
            >
              Maintenance
            </button>
          </div>
        </div>
      </Card>

      {/* Main Table */}
      {isLoading ? (
        <LoadingSpinner message="Querying laboratory registry..." />
      ) : filteredLabs.length === 0 ? (
        <div className="p-10 text-center bg-white border border-slate-200 rounded-xl">
          <FlaskConical className="w-10 h-10 text-slate-300 mx-auto mb-2" />
          <p className="text-sm font-semibold text-slate-700">No laboratories found</p>
          <p className="text-xs text-slate-400 mt-0.5">Try adjusting your search keywords.</p>
        </div>
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden border border-slate-200 shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
              <thead className="bg-slate-50 text-slate-700 font-semibold uppercase text-[10px] tracking-wider">
                <tr>
                  <th className="px-4 py-3">Room / Venue</th>
                  <th className="px-4 py-3">Building Location</th>
                  <th className="px-4 py-3">Workstation Capacity</th>
                  <th className="px-4 py-3">Operational Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {filteredLabs.map((l) => (
                  <tr key={l.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="w-7 h-7 rounded-lg bg-cyan-50 text-cyan-700 border border-cyan-200 flex items-center justify-center font-bold font-mono text-xs">
                          {l.room_number.slice(0, 2)}
                        </div>
                        <span className="font-mono font-bold text-slate-900">{l.room_number}</span>
                      </div>
                    </td>

                    <td className="px-4 py-3 text-slate-700 font-medium">
                      <div className="flex items-center gap-1.5">
                        <Building className="w-3.5 h-3.5 text-slate-400" />
                        <span>{l.building}</span>
                      </div>
                    </td>

                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1.5 font-semibold text-slate-800">
                        <Monitor className="w-3.5 h-3.5 text-indigo-500" />
                        <span>{l.workstation_capacity} Workstations</span>
                      </div>
                    </td>

                    <td className="px-4 py-3">
                      {l.is_operational ? (
                        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium bg-emerald-50 text-emerald-700 border border-emerald-200">
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
                          Operational
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium bg-rose-50 text-rose-700 border border-rose-200">
                          <span className="w-1.5 h-1.5 rounded-full bg-rose-500"></span>
                          Under Maintenance
                        </span>
                      )}
                    </td>

                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => openEditModal(l)}
                          icon={<Edit2 className="w-3.5 h-3.5" />}
                        >
                          Edit
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => openDeleteModal(l)}
                          className="text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                          icon={<Trash2 className="w-3.5 h-3.5" />}
                        >
                          Delete
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* CREATE MODAL */}
      <Modal
        isOpen={isCreateOpen}
        onClose={() => setIsCreateOpen(false)}
        title="Add Laboratory Room"
        description="Register a laboratory venue for scheduled B.Tech laboratory sessions"
        maxWidth="md"
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Room Code / Number *</label>
            <input
              type="text"
              required
              placeholder="e.g., LAB-101, VLSI-LAB"
              value={formData.room_number}
              onChange={(e) => setFormData({ ...formData, room_number: e.target.value })}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono uppercase"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Building Location *</label>
            <input
              type="text"
              required
              placeholder="e.g., Computing Complex, Block A"
              value={formData.building}
              onChange={(e) => setFormData({ ...formData, building: e.target.value })}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Workstation Capacity *</label>
            <input
              type="number"
              required
              min={1}
              max={300}
              value={formData.workstation_capacity}
              onChange={(e) => setFormData({ ...formData, workstation_capacity: Number(e.target.value) })}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setIsCreateOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" size="sm" type="submit" disabled={actionLoading}>
              {actionLoading ? 'Saving...' : 'Register Lab'}
            </Button>
          </div>
        </form>
      </Modal>

      {/* EDIT MODAL */}
      <Modal
        isOpen={isEditOpen}
        onClose={() => setIsEditOpen(false)}
        title={`Edit Laboratory: ${selectedLab?.room_number}`}
        description="Update venue details, capacity, and operational readiness"
        maxWidth="md"
      >
        <form onSubmit={handleEdit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Room Code / Number *</label>
            <input
              type="text"
              required
              value={formData.room_number}
              onChange={(e) => setFormData({ ...formData, room_number: e.target.value })}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg font-mono uppercase"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Building Location *</label>
            <input
              type="text"
              required
              value={formData.building}
              onChange={(e) => setFormData({ ...formData, building: e.target.value })}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Workstation Capacity *</label>
            <input
              type="number"
              required
              value={formData.workstation_capacity}
              onChange={(e) => setFormData({ ...formData, workstation_capacity: Number(e.target.value) })}
              className="w-full px-3 py-2 text-xs border border-slate-300 rounded-lg"
            />
          </div>

          <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold text-slate-800">Operational Readiness</div>
              <div className="text-[11px] text-slate-500">Uncheck if the lab is undergoing repairs or maintenance</div>
            </div>
            <input
              type="checkbox"
              checked={formData.is_operational}
              onChange={(e) => setFormData({ ...formData, is_operational: e.target.checked })}
              className="w-4 h-4 text-cyan-600 rounded border-slate-300"
            />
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

      {/* DELETE CONFIRMATION MODAL */}
      <Modal
        isOpen={isDeleteOpen}
        onClose={() => setIsDeleteOpen(false)}
        title="Delete Laboratory Room"
        description="Verify laboratory room removal"
        maxWidth="md"
      >
        <div className="space-y-3">
          <p className="text-xs text-slate-600">
            Are you sure you want to remove laboratory room <strong className="text-slate-900">{selectedLab?.room_number}</strong>?
          </p>
          <div className="p-3 bg-amber-50 border border-amber-200 rounded-lg text-xs text-amber-800">
            <strong>Collision Prevention Invariant:</strong> If this laboratory room has scheduled B.Tech sessions, deletion will be blocked by foreign key constraints.
          </div>

          <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
            <Button variant="secondary" size="sm" onClick={() => setIsDeleteOpen(false)}>
              Cancel
            </Button>
            <Button variant="danger" size="sm" onClick={handleDelete} disabled={actionLoading}>
              {actionLoading ? 'Deleting...' : 'Confirm Deletion'}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
};
