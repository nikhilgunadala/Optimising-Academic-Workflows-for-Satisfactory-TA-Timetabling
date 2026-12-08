import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { adminApi } from '../../api/admin';
import { Button } from '../../components/common/Button';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  FileSpreadsheet,
  Upload,
  CheckCircle2,
  Cpu,
  Layers,
  Users,
  GraduationCap,
  FlaskConical,
  BookOpen,
  CalendarDays,
  Sparkles,
} from 'lucide-react';

export const DatasetImportPage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [importResult, setImportResult] = useState<any | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selected = e.target.files[0];
      if (!selected.name.endsWith('.xlsx') && !selected.name.endsWith('.xls')) {
        setError('Please select a valid Excel workbook (.xlsx).');
        return;
      }
      setFile(selected);
      setError(null);
      setImportResult(null);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select an Excel dataset file to upload.');
      return;
    }

    try {
      setIsUploading(true);
      setError(null);
      const res = await adminApi.uploadDatasetExcel(file);
      setImportResult(res.data);
    } catch (err: any) {
      setError(err.message || 'Failed to process dataset file. Please verify sheet names and column headers.');
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header with Neo Lights */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">
              University Dataset Ingestion
            </h2>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Bulk ingest students, faculty, laboratories, subjects, and laboratory sessions directly from a single Excel workbook
          </p>
        </div>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}

      {/* Main Upload Area */}
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Upload Card */}
        <div className="space-y-4">
          <div className="bg-white rounded-2xl border-2 border-dashed border-slate-300 hover:border-cyan-400 p-8 text-center transition-all duration-200 shadow-sm hover:shadow-neon-cyan relative group">
            <input
              type="file"
              accept=".xlsx,.xls"
              onChange={handleFileChange}
              className="absolute inset-0 w-full h-full opacity-0 cursor-pointer z-10"
              disabled={isUploading}
            />

            <div className="flex flex-col items-center justify-center space-y-3">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-cyan-500 to-indigo-600 text-white flex items-center justify-center shadow-neon-cyan group-hover:scale-105 transition-transform">
                <FileSpreadsheet className="w-8 h-8" />
              </div>

              <div>
                <h3 className="text-base font-bold text-slate-800">
                  {file ? file.name : 'Select or drop your university dataset Excel file'}
                </h3>
                <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
                  {file
                    ? `${(file.size / 1024).toFixed(1)} KB — Ready to process all sheets`
                    : 'Supports multi-sheet workbooks (.xlsx) containing Students, Faculty, Labs, Subjects, Sections, and Timetable'}
                </p>
              </div>

              <div className="pt-2">
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200 group-hover:bg-cyan-50 group-hover:text-cyan-800 group-hover:border-cyan-200 transition-colors">
                  <Upload className="w-3.5 h-3.5" />
                  {file ? 'Change Selected File' : 'Browse Files'}
                </span>
              </div>
            </div>
          </div>

          {/* Action Trigger */}
          {file && (
            <div className="flex items-center justify-between p-4 bg-gradient-to-r from-cyan-500/10 via-brand-500/10 to-indigo-500/10 border border-cyan-300 rounded-xl">
              <div>
                <div className="text-xs font-bold text-slate-900">Ready to Ingest Dataset</div>
                <div className="text-[11px] text-slate-500">The engine will read and synchronize all detected academic entities.</div>
              </div>

              <Button
                variant="primary"
                size="md"
                onClick={handleUpload}
                disabled={isUploading}
                icon={<Sparkles className="w-4 h-4 text-cyan-300" />}
                className="bg-gradient-to-r from-cyan-600 via-brand-600 to-indigo-600 hover:from-cyan-500 hover:to-indigo-500 shadow-neon-blue font-bold"
              >
                {isUploading ? 'Processing Dataset...' : '⚡ Process Dataset Now'}
              </Button>
            </div>
          )}

          {isUploading && (
            <div className="p-6 bg-white rounded-xl border border-slate-200 text-center shadow-neon-cyan">
              <LoadingSpinner message="Extracting sheets, validating columns, and updating database tables..." />
            </div>
          )}

          {/* Ingestion Results Hero */}
          {importResult && (
            <div className="p-5 bg-white rounded-2xl border border-emerald-300 shadow-neon-emerald space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-emerald-500 text-white flex items-center justify-center shadow-neon-emerald">
                    <CheckCircle2 className="w-6 h-6" />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">Dataset Successfully Ingested &amp; Synchronized!</h3>
                    <p className="text-xs text-emerald-700">All entities have been loaded into database tables and are ready for scheduling.</p>
                  </div>
                </div>

                <Link to="/admin/scheduling">
                  <Button
                    variant="primary"
                    size="sm"
                    icon={<Cpu className="w-4 h-4" />}
                    className="bg-emerald-600 hover:bg-emerald-500 shadow-neon-emerald"
                  >
                    Generate Timetable
                  </Button>
                </Link>
              </div>

              {/* Stats Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 pt-2">
                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase">
                    <span>Students</span>
                    <Users className="w-4 h-4 text-indigo-600" />
                  </div>
                  <div className="text-xl font-black text-slate-900 mt-1">{importResult.students_imported}</div>
                  <div className="text-[10px] text-slate-400">M.Tech &amp; Ph.D. TAs</div>
                </div>

                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase">
                    <span>Faculty</span>
                    <GraduationCap className="w-4 h-4 text-purple-600" />
                  </div>
                  <div className="text-xl font-black text-slate-900 mt-1">{importResult.faculty_imported}</div>
                  <div className="text-[10px] text-slate-400">Instructors &amp; Guides</div>
                </div>

                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase">
                    <span>Laboratories</span>
                    <FlaskConical className="w-4 h-4 text-cyan-600" />
                  </div>
                  <div className="text-xl font-black text-slate-900 mt-1">{importResult.laboratories_imported}</div>
                  <div className="text-[10px] text-slate-400">Venues Configured</div>
                </div>

                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase">
                    <span>Subjects</span>
                    <BookOpen className="w-4 h-4 text-emerald-600" />
                  </div>
                  <div className="text-xl font-black text-slate-900 mt-1">{importResult.subjects_imported}</div>
                  <div className="text-[10px] text-slate-400">Laboratory Courses</div>
                </div>

                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase">
                    <span>Sections</span>
                    <Layers className="w-4 h-4 text-amber-600" />
                  </div>
                  <div className="text-xl font-black text-slate-900 mt-1">{importResult.sections_imported}</div>
                  <div className="text-[10px] text-slate-400">B.Tech Cohorts</div>
                </div>

                <div className="p-3 bg-slate-50 rounded-xl border border-slate-200">
                  <div className="flex items-center justify-between text-[11px] font-bold text-slate-500 uppercase">
                    <span>Lab Sessions</span>
                    <CalendarDays className="w-4 h-4 text-rose-600" />
                  </div>
                  <div className="text-xl font-black text-slate-900 mt-1">{importResult.sessions_imported}</div>
                  <div className="text-[10px] text-slate-400">Timetable Slots</div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

