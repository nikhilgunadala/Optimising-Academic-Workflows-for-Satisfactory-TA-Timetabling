import React, { useEffect, useState } from 'react';
import { adminApi } from '../../api/admin';
import { AuditLog } from '../../types';
import { Card } from '../../components/common/Card';
import { Badge } from '../../components/common/Badge';
import { Button } from '../../components/common/Button';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { ShieldAlert, RefreshCw, Filter, ShieldCheck } from 'lucide-react';

export const AuditLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [entityFilter, setEntityFilter] = useState('');
  const [actionFilter, setActionFilter] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await adminApi.getAuditLogs({
        entity_name: entityFilter || undefined,
        action: actionFilter || undefined,
        limit: 100,
      });
      setLogs(data);
    } catch (err: any) {
      setError(err.message || 'Failed to query audit logs.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, [entityFilter, actionFilter]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">System Audit Trail</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Immutable log of administrative operations with automated sensitive key redaction
          </p>
        </div>

        <Button
          variant="outline"
          size="sm"
          onClick={loadLogs}
          isLoading={isLoading}
          icon={<RefreshCw className="w-3.5 h-3.5" />}
        >
          Refresh Logs
        </Button>
      </div>

      <Alert type="info">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-sky-600 shrink-0" />
          <span>
            Audit records strictly redact sensitive security parameters including passwords, OTPs,
            and JWT credentials to prevent credential leakage in compliance with ISO/IEC standards.
          </span>
        </div>
      </Alert>

      {error && <Alert type="error">{error}</Alert>}

      {/* Filter Row */}
      <Card bodyClassName="p-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div>
            <label className="block text-xs font-semibold text-slate-600 uppercase mb-1">
              Filter by Entity Name
            </label>
            <input
              type="text"
              placeholder="e.g. students, faculties, departments, timetable_versions"
              value={entityFilter}
              onChange={(e) => setEntityFilter(e.target.value)}
              className="w-full border border-slate-300 rounded-lg p-2"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 uppercase mb-1">
              Filter by Action Type
            </label>
            <input
              type="text"
              placeholder="e.g. STUDENT_CREATED, SCHEDULING_GENERATION_COMPLETED"
              value={actionFilter}
              onChange={(e) => setActionFilter(e.target.value)}
              className="w-full border border-slate-300 rounded-lg p-2 font-mono uppercase"
            />
          </div>
        </div>
      </Card>

      {/* Logs Table */}
      {isLoading ? (
        <LoadingSpinner message="Querying audit records..." />
      ) : logs.length === 0 ? (
        <div className="p-8 text-center text-slate-400 bg-white border border-slate-200 rounded-xl">
          No audit records matched the filter criteria.
        </div>
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-700 font-semibold">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor Role</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Entity</th>
                <th className="px-4 py-3">Entity ID</th>
                <th className="px-4 py-3">Details / Changes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono text-[11px]">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-4 py-3 font-sans text-slate-600 whitespace-nowrap">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={log.actor_role === 'ADMIN' ? 'purple' : 'info'} size="sm">
                      {log.actor_role}
                    </Badge>
                  </td>
                  <td className="px-4 py-3 font-bold text-slate-900">{log.action}</td>
                  <td className="px-4 py-3 text-slate-700">{log.entity_name}</td>
                  <td className="px-4 py-3 text-slate-400 font-mono">
                    {log.entity_id.slice(0, 8)}...
                  </td>
                  <td className="px-4 py-3 font-mono text-[10px] text-slate-600 max-w-xs truncate">
                    {log.changes ? JSON.stringify(log.changes) : '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
};

