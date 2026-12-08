import React, { useEffect, useState } from 'react';
import { adminApi } from '../../api/admin';
import { SystemSetting, ApiError } from '../../types';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Modal } from '../../components/common/Modal';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { Settings as SettingsIcon, Edit2, CheckCircle2 } from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const [settings, setSettings] = useState<SystemSetting[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [isEditOpen, setIsEditOpen] = useState(false);
  const [selectedSetting, setSelectedSetting] = useState<SystemSetting | null>(null);
  const [formValue, setFormValue] = useState('');
  const [formDescription, setFormDescription] = useState('');

  const loadSettings = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await adminApi.getSystemSettings();
      setSettings(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load system settings.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const openEditModal = (s: SystemSetting) => {
    setSelectedSetting(s);
    setFormValue(typeof s.value === 'string' ? s.value : JSON.stringify(s.value));
    setFormDescription(s.description || '');
    setIsEditOpen(true);
  };

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSetting) return;

    try {
      setError(null);
      let parsedValue: any = formValue;
      try {
        parsedValue = JSON.parse(formValue);
      } catch {
        parsedValue = formValue;
      }

      await adminApi.updateSystemSetting(selectedSetting.key, {
        value: parsedValue,
        description: formDescription,
      });
      setSuccess(`System setting '${selectedSetting.key}' updated successfully.`);
      setIsEditOpen(false);
      await loadSettings();
    } catch (err) {
      const apiErr = err as ApiError;
      setError(apiErr.message || 'Failed to update system setting.');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">System Configuration Settings</h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Global institutional settings and scheduling allocation parameters
        </p>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}
      {success && <Alert type="success" onClose={() => setSuccess(null)}>{success}</Alert>}

      {isLoading ? (
        <LoadingSpinner message="Querying system settings table..." />
      ) : settings.length === 0 ? (
        <div className="p-8 text-center text-slate-400 bg-white border border-slate-200 rounded-xl">
          No system settings registered. Default hard-coded institutional policies apply.
        </div>
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-700 font-semibold">
              <tr>
                <th className="px-4 py-3">Setting Key</th>
                <th className="px-4 py-3">Configured Value</th>
                <th className="px-4 py-3">Description</th>
                <th className="px-4 py-3">Last Updated</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {settings.map((s) => (
                <tr key={s.key} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-4 py-3 font-mono font-bold text-slate-900">{s.key}</td>
                  <td className="px-4 py-3 font-mono">
                    <Badge variant="purple">{JSON.stringify(s.value)}</Badge>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{s.description || '-'}</td>
                  <td className="px-4 py-3 text-slate-400">
                    {new Date(s.updated_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => openEditModal(s)}
                      icon={<Edit2 className="w-3.5 h-3.5" />}
                    >
                      Update
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      {/* Edit Setting Modal */}
      <Modal
        isOpen={isEditOpen}
        onClose={() => setIsEditOpen(false)}
        title={`Configure Setting: ${selectedSetting?.key}`}
      >
        <form onSubmit={handleUpdate} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Configuration Value
            </label>
            <input
              type="text"
              required
              value={formValue}
              onChange={(e) => setFormValue(e.target.value)}
              className="w-full text-xs border border-slate-300 rounded-lg p-2 font-mono"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 uppercase mb-1">
              Description
            </label>
            <textarea
              rows={2}
              value={formDescription}
              onChange={(e) => setFormDescription(e.target.value)}
              className="w-full text-xs border border-slate-300 rounded-lg p-2"
            />
          </div>

          <div className="flex justify-end gap-2 pt-4 border-t border-slate-100">
            <Button type="button" variant="outline" size="sm" onClick={() => setIsEditOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm">
              Save Setting
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

