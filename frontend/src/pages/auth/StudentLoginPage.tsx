import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../auth/AuthContext';
import { authApi } from '../../api/auth';
import { Button } from '../../components/common/Button';
import { Alert } from '../../components/common/Alert';
import {
  UserCheck,
  Lock,
  ArrowRight,
  UserPlus,
} from 'lucide-react';
import { ApiError } from '../../types';

export const StudentLoginPage: React.FC = () => {
  const navigate = useNavigate();
  const { setAuthSession } = useAuth();

  const [mode, setMode] = useState<'LOGIN' | 'REGISTER'>('LOGIN');
  const [registrationNumber, setRegistrationNumber] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const switchMode = (nextMode: 'LOGIN' | 'REGISTER') => {
    setMode(nextMode);
    setError(null);
    setSuccess(null);
    setPassword('');
    setConfirmPassword('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    const normalizedRegistrationNumber = registrationNumber.trim().toUpperCase();

    if (!normalizedRegistrationNumber) {
      setError('Please provide your university registration number.');
      return;
    }

    if (!password) {
      setError('Please provide your password.');
      return;
    }

    if (mode === 'REGISTER') {
      if (password.length < 6) {
        setError('Password must be at least 6 characters long.');
        return;
      }

      if (password !== confirmPassword) {
        setError('Passwords do not match.');
        return;
      }
    }

    setIsLoading(true);

    try {
      if (mode === 'REGISTER') {
        await authApi.studentRegister(
          normalizedRegistrationNumber,
          password
        );

        setSuccess(
          'Student account registered successfully. Please sign in with your registration number and password.'
        );

        setMode('LOGIN');
        setPassword('');
        setConfirmPassword('');
      } else {
        const tokenData = await authApi.studentLogin(
          normalizedRegistrationNumber,
          password
        );

        setAuthSession(tokenData);
        navigate('/student', { replace: true });
      }
    } catch (err) {
      const apiErr = err as ApiError;

      setError(
        apiErr.message ||
          (mode === 'REGISTER'
            ? 'Unable to register the student account.'
            : 'Invalid registration number or password.')
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div>
      <div className="mb-6">
        <h3 className="text-lg font-bold text-slate-900">
          Student Assistant Portal
        </h3>

        <p className="text-xs text-slate-500 mt-1">
          {mode === 'LOGIN'
            ? 'Sign in using your university registration number and password.'
            : 'Create your student portal password using your assigned registration number.'}
        </p>
      </div>

      <div className="grid grid-cols-2 p-1 bg-slate-100 rounded-lg mb-6">
        <button
          type="button"
          onClick={() => switchMode('LOGIN')}
          className={`py-2 text-xs font-semibold rounded-md transition-colors ${
            mode === 'LOGIN'
              ? 'bg-white text-slate-900 shadow-xs'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          Sign In
        </button>

        <button
          type="button"
          onClick={() => switchMode('REGISTER')}
          className={`py-2 text-xs font-semibold rounded-md transition-colors ${
            mode === 'REGISTER'
              ? 'bg-white text-slate-900 shadow-xs'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          Register
        </button>
      </div>

      {error && (
        <Alert
          type="error"
          className="mb-4"
          onClose={() => setError(null)}
        >
          {error}
        </Alert>
      )}

      {success && (
        <Alert
          type="success"
          className="mb-4"
          onClose={() => setSuccess(null)}
        >
          {success}
        </Alert>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label
            htmlFor="regNo"
            className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1"
          >
            Registration Number
          </label>

          <div className="relative rounded-lg shadow-xs">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
              <UserCheck className="w-4 h-4" />
            </div>

            <input
              id="regNo"
              type="text"
              required
              value={registrationNumber}
              onChange={(e) =>
                setRegistrationNumber(e.target.value.toUpperCase())
              }
              placeholder="e.g. 2025MTECHCSE01"
              className="block w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500 uppercase font-medium transition-colors"
            />
          </div>
        </div>

        <div>
          <label
            htmlFor="password"
            className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1"
          >
            Password
          </label>

          <div className="relative rounded-lg shadow-xs">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
              <Lock className="w-4 h-4" />
            </div>

            <input
              id="password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              className="block w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500 transition-colors"
            />
          </div>
        </div>

        {mode === 'REGISTER' && (
          <div>
            <label
              htmlFor="confirmPassword"
              className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1"
            >
              Confirm Password
            </label>

            <div className="relative rounded-lg shadow-xs">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                <Lock className="w-4 h-4" />
              </div>

              <input
                id="confirmPassword"
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter your password"
                className="block w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500 transition-colors"
              />
            </div>
          </div>
        )}

        <Button
          type="submit"
          variant="primary"
          className="w-full mt-2"
          isLoading={isLoading}
          icon={
            mode === 'LOGIN' ? (
              <ArrowRight className="w-4 h-4" />
            ) : (
              <UserPlus className="w-4 h-4" />
            )
          }
        >
          {mode === 'LOGIN'
            ? 'Sign In to Student Portal'
            : 'Create Student Account'}
        </Button>
      </form>

      <div className="mt-5 p-3 rounded-lg bg-slate-50 border border-slate-200 text-[11px] text-slate-500">
        <p className="font-semibold text-slate-700 mb-0.5">
          Note on Scheduling Eligibility:
        </p>

        Students with marked ineligibility can still access this self-service
        portal to review profile data and timetable records.
      </div>
    </div>
  );
};