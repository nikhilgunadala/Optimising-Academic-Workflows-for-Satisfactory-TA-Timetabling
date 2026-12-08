import React, { useEffect, useState } from 'react';
import { adminApi } from '../../api/admin';
import { Card } from '../../components/common/Card';
import { Badge } from '../../components/common/Badge';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { Compass, Info } from 'lucide-react';

export const ResearchAreasPage: React.FC = () => {
  const [areas, setAreas] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadAreas = async () => {
      try {
        setIsLoading(true);
        const data = await adminApi.listResearchAreas();
        setAreas(data);
      } catch (err: any) {
        setError(err.message || 'Failed to load research areas.');
      } finally {
        setIsLoading(false);
      }
    };
    loadAreas();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Faculty Research Domains</h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Academic research areas registered across faculty profiles and student research domains
        </p>
      </div>

      <Alert type="info" title="Relational Domain Architecture">
        In the approved schema, research areas are modeled as relationship attributes bound to faculty
        members via <code>faculty_research_areas</code> and student research profiles. They are matched
        in Pass 3 of the CP-SAT engine to maximize domain synergy between TAs and lab sessions.
      </Alert>

      {error && <Alert type="error">{error}</Alert>}

      {isLoading ? (
        <LoadingSpinner message="Querying distinct research areas..." />
      ) : areas.length === 0 ? (
        <div className="p-8 text-center text-slate-400 bg-white border border-slate-200 rounded-xl">
          No research areas currently registered across faculty profiles.
        </div>
      ) : (
        <Card
          title={`Registered Research Domains (${areas.length})`}
          subtitle="Distinct academic research areas actively represented in the university registry"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
            {areas.map((area, idx) => (
              <div
                key={idx}
                className="p-3 rounded-lg border border-slate-200 bg-slate-50/60 flex items-center justify-between"
              >
                <div className="flex items-center gap-2">
                  <Compass className="w-4 h-4 text-brand-600 shrink-0" />
                  <span className="text-xs font-semibold text-slate-800">{area}</span>
                </div>
                <Badge variant="info" size="sm">
                  Active
                </Badge>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
};

