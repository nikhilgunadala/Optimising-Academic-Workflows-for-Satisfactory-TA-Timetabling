import React, { useState, useEffect } from 'react';
import {
  FileSpreadsheet,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Eye,
  ArrowRight,
  Database,
  ShieldAlert,
} from 'lucide-react';
import {
  integrationsApi,
  GoogleSheetsStatus,
  GoogleSheetsPreviewResponse,
  GoogleSheetsSyncResponse,
} from '../../api/integrations';

export const DataIntegrationPage: React.FC = () => {
  const [status, setStatus] = useState<GoogleSheetsStatus | null>(null);
  const [loadingStatus, setLoadingStatus] = useState(true);
  const [spreadsheetId, setSpreadsheetId] = useState('');
  const [worksheetName, setWorksheetName] = useState('Form Responses 1');

  // Preview state
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewData, setPreviewData] = useState<GoogleSheetsPreviewResponse | null>(null);
  const [showPreviewModal, setShowPreviewModal] = useState(false);

  // Sync state
  const [syncLoading, setSyncLoading] = useState(false);
  const [syncResult, setSyncResult] = useState<GoogleSheetsSyncResponse | null>(null);
  const [syncError, setSyncError] = useState<string | null>(null);

  const loadStatus = async () => {
    try {
      setLoadingStatus(true);
      const res = await integrationsApi.getStatus();
      setStatus(res);
      if (res.spreadsheet_id) {
        setSpreadsheetId(res.spreadsheet_id);
      }
      if (res.worksheet_name) {
        setWorksheetName(res.worksheet_name);
      }
    } catch (err: any) {
      console.error('Failed to load Google Sheets status:', err);
    } finally {
      setLoadingStatus(false);
    }
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handlePreview = async () => {
    try {
      setPreviewLoading(true);
      setSyncError(null);
      const res = await integrationsApi.previewSync(spreadsheetId, worksheetName);
      setPreviewData(res);
      setShowPreviewModal(true);
    } catch (err: any) {
      setSyncError(err.message || 'Failed to fetch preview from Google Sheets.');
    } finally {
      setPreviewLoading(false);
    }
  };

  const handleSync = async () => {
    try {
      setSyncLoading(true);
      setSyncError(null);
      setSyncResult(null);
      const res = await integrationsApi.executeSync(spreadsheetId, worksheetName);
      setSyncResult(res);
      // Refresh preview if open
      if (showPreviewModal) {
        setShowPreviewModal(false);
      }
    } catch (err: any) {
      setSyncError(err.message || 'Synchronization failed.');
    } finally {
      setSyncLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900 flex items-center space-x-2">
          <FileSpreadsheet className="w-7 h-7 text-primary-600" />
          <span>Google Sheets &amp; Forms Synchronization</span>
        </h1>
        <p className="mt-1 text-sm text-gray-500">
          Synchronize student candidate profiles, course preferences, prior lab experience, and exception-based availability directly into the scheduling engine.
        </p>
      </div>

      {/* Integration Status Card */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        <div className="flex items-center justify-between border-b border-gray-100 pb-4 mb-4">
          <div className="flex items-center space-x-3">
            <div className={`p-2 rounded-lg ${status?.configured ? 'bg-emerald-50 text-emerald-600' : 'bg-amber-50 text-amber-600'}`}>
              <Database className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-gray-900">Google Sheets API Connection</h2>
              <p className="text-xs text-gray-500">Service account credentials and worksheet parameters</p>
            </div>
          </div>
          <div>
            {loadingStatus ? (
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-700">
                Checking status...
              </span>
            ) : status?.configured ? (
              <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-100 text-emerald-800">
                <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                Configured &amp; Ready
              </span>
            ) : (
              <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-amber-100 text-amber-800">
                <AlertTriangle className="w-3.5 h-3.5 mr-1" />
                Configuration Incomplete
              </span>
            )}
          </div>
        </div>

        <div className="bg-gray-50 rounded-md p-4 text-sm text-gray-700 mb-6">
          <p className="font-medium text-gray-900 mb-1">Status Message:</p>
          <p className="text-gray-600">{status?.message || 'Inspecting environment settings...'}</p>
        </div>

        {/* Configuration Form */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
          <div>
            <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1">
              Google Spreadsheet ID
            </label>
            <input
              type="text"
              value={spreadsheetId}
              onChange={(e) => setSpreadsheetId(e.target.value)}
              placeholder="e.g. 1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms"
              className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm font-mono focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
            <p className="mt-1 text-xs text-gray-400">Found in the Google Sheet URL between /d/ and /edit</p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 uppercase tracking-wider mb-1">
              Worksheet / Tab Name
            </label>
            <input
              type="text"
              value={worksheetName}
              onChange={(e) => setWorksheetName(e.target.value)}
              placeholder="Form Responses 1"
              className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
            <p className="mt-1 text-xs text-gray-400">The tab where Google Forms submits responses</p>
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex items-center justify-end space-x-3 pt-4 border-t border-gray-100">
          <button
            onClick={handlePreview}
            disabled={previewLoading || syncLoading}
            className="inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50"
          >
            {previewLoading ? (
              <RefreshCw className="w-4 h-4 mr-2 animate-spin text-gray-500" />
            ) : (
              <Eye className="w-4 h-4 mr-2 text-gray-500" />
            )}
            Dry-Run Preview
          </button>

          <button
            onClick={handleSync}
            disabled={syncLoading || previewLoading}
            className="inline-flex items-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 disabled:opacity-50"
          >
            {syncLoading ? (
              <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
            ) : (
              <RefreshCw className="w-4 h-4 mr-2" />
            )}
            Sync Google Sheet
          </button>
        </div>
      </div>

      {/* Sync Error Alert */}
      {syncError && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-start space-x-3">
          <XCircle className="w-5 h-5 text-red-600 mt-0.5 flex-shrink-0" />
          <div className="flex-1">
            <h3 className="text-sm font-semibold text-red-900">Synchronization Error</h3>
            <p className="text-sm text-red-700 mt-1">{syncError}</p>
          </div>
        </div>
      )}

      {/* Sync Success Alert */}
      {syncResult && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-5">
          <div className="flex items-start space-x-3">
            <CheckCircle2 className="w-6 h-6 text-emerald-600 flex-shrink-0" />
            <div className="flex-1">
              <h3 className="text-base font-semibold text-emerald-900">Synchronization Completed Successfully</h3>
              <p className="text-sm text-emerald-700 mt-1">{syncResult.message}</p>
              <div className="mt-4 grid grid-cols-3 gap-4 border-t border-emerald-200 pt-3">
                <div>
                  <span className="text-xs text-emerald-600 uppercase font-bold">Total Processed</span>
                  <p className="text-lg font-bold text-emerald-900">{syncResult.total_processed}</p>
                </div>
                <div>
                  <span className="text-xs text-emerald-600 uppercase font-bold">New Students Inserted</span>
                  <p className="text-lg font-bold text-emerald-900">{syncResult.records_inserted}</p>
                </div>
                <div>
                  <span className="text-xs text-emerald-600 uppercase font-bold">Existing Profiles Updated</span>
                  <p className="text-lg font-bold text-emerald-900">{syncResult.records_updated}</p>
                </div>
              </div>
              <p className="text-xs text-emerald-600 mt-3">
                Transactional audit log recorded under action <b>GOOGLE_SHEET_SYNC</b>.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Preview Modal / Drawer */}
      {showPreviewModal && previewData && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-black bg-opacity-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-4xl w-full p-6 max-h-[90vh] flex flex-col">
            <div className="flex items-center justify-between border-b pb-4 mb-4">
              <div>
                <h3 className="text-lg font-bold text-gray-900">Google Sheet Synchronization Dry-Run Preview</h3>
                <p className="text-xs text-gray-500">Inspection without committing changes to database</p>
              </div>
              <button
                onClick={() => setShowPreviewModal(false)}
                className="text-gray-400 hover:text-gray-600"
              >
                &times;
              </button>
            </div>

            {/* Metrics Grid */}
            <div className="grid grid-cols-4 gap-3 mb-4">
              <div className="bg-gray-50 p-3 rounded-lg border border-gray-200 text-center">
                <span className="text-xs text-gray-500">Total Rows</span>
                <p className="text-xl font-bold text-gray-900">{previewData.total_rows}</p>
              </div>
              <div className="bg-emerald-50 p-3 rounded-lg border border-emerald-200 text-center">
                <span className="text-xs text-emerald-700">To Create (New)</span>
                <p className="text-xl font-bold text-emerald-800">{previewData.rows_to_create}</p>
              </div>
              <div className="bg-blue-50 p-3 rounded-lg border border-blue-200 text-center">
                <span className="text-xs text-blue-700">To Update</span>
                <p className="text-xl font-bold text-blue-800">{previewData.rows_to_update}</p>
              </div>
              <div className={`p-3 rounded-lg border text-center ${previewData.duplicate_registration_numbers.length > 0 ? 'bg-red-50 border-red-200' : 'bg-gray-50 border-gray-200'}`}>
                <span className={`text-xs ${previewData.duplicate_registration_numbers.length > 0 ? 'text-red-700 font-bold' : 'text-gray-500'}`}>
                  Duplicates
                </span>
                <p className={`text-xl font-bold ${previewData.duplicate_registration_numbers.length > 0 ? 'text-red-800' : 'text-gray-900'}`}>
                  {previewData.duplicate_registration_numbers.length}
                </p>
              </div>
            </div>

            {/* Duplicate Flag Alert */}
            {previewData.duplicate_registration_numbers.length > 0 && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4 flex items-start space-x-2">
                <ShieldAlert className="w-5 h-5 text-red-600 mt-0.5 flex-shrink-0" />
                <div className="text-xs text-red-800">
                  <p className="font-bold">Duplicate Registration Numbers Detected:</p>
                  <p>{previewData.duplicate_registration_numbers.join(', ')}</p>
                  <p className="mt-1">
                    Synchronization will be rejected by the server until duplicate candidate submissions are resolved in the sheet.
                  </p>
                </div>
              </div>
            )}

            {/* Validation Errors */}
            {previewData.validation_errors.length > 0 && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4 max-h-36 overflow-y-auto">
                <p className="text-xs font-bold text-red-900 mb-1">
                  Validation Errors ({previewData.validation_errors.length} rows):
                </p>
                <ul className="text-xs text-red-700 space-y-1">
                  {previewData.validation_errors.map((ve, idx) => (
                    <li key={idx}>
                      Row {ve.row_number} [{ve.registration_number}]: {ve.errors.join('; ')}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Sample Rows Table */}
            <div className="flex-1 overflow-y-auto border border-gray-200 rounded-lg">
              <table className="min-w-full divide-y divide-gray-200 text-xs">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-3 py-2 text-left font-semibold text-gray-700">Row</th>
                    <th className="px-3 py-2 text-left font-semibold text-gray-700">Roll No</th>
                    <th className="px-3 py-2 text-left font-semibold text-gray-700">Full Name</th>
                    <th className="px-3 py-2 text-left font-semibold text-gray-700">Email</th>
                    <th className="px-3 py-2 text-left font-semibold text-gray-700">Program</th>
                    <th className="px-3 py-2 text-left font-semibold text-gray-700">Dept</th>
                    <th className="px-3 py-2 text-left font-semibold text-gray-700">Year</th>
                    <th className="px-3 py-2 text-left font-semibold text-gray-700">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200 bg-white">
                  {previewData.sample_rows.map((r, idx) => (
                    <tr key={idx} className="hover:bg-gray-50">
                      <td className="px-3 py-2 text-gray-500 font-mono">{r.row_number}</td>
                      <td className="px-3 py-2 font-mono font-medium text-gray-900">{r.registration_number}</td>
                      <td className="px-3 py-2 text-gray-800">{r.full_name}</td>
                      <td className="px-3 py-2 text-gray-600">{r.email}</td>
                      <td className="px-3 py-2 text-gray-700">{r.degree_program}</td>
                      <td className="px-3 py-2 text-gray-700">{r.department_code}</td>
                      <td className="px-3 py-2 text-gray-700">{r.enrollment_year}</td>
                      <td className="px-3 py-2">
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold ${
                            r.status === 'DUPLICATE'
                              ? 'bg-red-100 text-red-800'
                              : r.status === 'CREATE'
                              ? 'bg-emerald-100 text-emerald-800'
                              : 'bg-blue-100 text-blue-800'
                          }`}
                        >
                          {r.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Modal Footer */}
            <div className="flex items-center justify-between border-t pt-4 mt-4">
              <span className="text-xs text-gray-500">
                {previewData.valid_count} of {previewData.total_rows} rows valid for ingestion.
              </span>
              <div className="flex space-x-2">
                <button
                  onClick={() => setShowPreviewModal(false)}
                  className="px-4 py-2 border border-gray-300 rounded-md text-xs font-medium text-gray-700 hover:bg-gray-50"
                >
                  Close
                </button>
                <button
                  onClick={handleSync}
                  disabled={previewData.duplicate_registration_numbers.length > 0 || previewData.validation_errors.length > 0 || syncLoading}
                  className="inline-flex items-center px-4 py-2 bg-primary-600 border border-transparent rounded-md text-xs font-medium text-white hover:bg-primary-700 disabled:opacity-50"
                >
                  Confirm &amp; Sync
                  <ArrowRight className="w-3.5 h-3.5 ml-1" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

