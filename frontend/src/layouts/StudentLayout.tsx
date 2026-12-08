import React from 'react';
import { Outlet } from 'react-router-dom';
import { Navbar } from '../components/common/Navbar';
import { Sidebar } from '../components/common/Sidebar';

export const StudentLayout: React.FC = () => {
  return (
    <div className="min-h-screen bg-slate-100/70 flex flex-col">
      <Navbar />
      <div className="flex flex-1 relative overflow-x-hidden">
        <Sidebar />
        <main className="flex-1 p-6 max-w-6xl mx-auto w-full overflow-y-auto transition-all duration-300">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
