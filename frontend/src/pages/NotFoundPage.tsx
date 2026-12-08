import React from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/common/Button';
import { Home } from 'lucide-react';

export const NotFoundPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center p-4 text-center">
      <div className="w-16 h-16 rounded-2xl bg-slate-200 flex items-center justify-center text-slate-500 font-bold text-2xl mb-4">
        404
      </div>
      <h1 className="text-xl font-bold text-slate-900">Page Not Found</h1>
      <p className="text-xs text-slate-500 max-w-sm mt-1 mb-6">
        The requested routing endpoint does not exist in the Timetable Allocation frontend portal.
      </p>
      <Link to="/login/admin">
        <Button variant="primary" size="sm" icon={<Home className="w-4 h-4" />}>
          Return to Portal
        </Button>
      </Link>
    </div>
  );
};

