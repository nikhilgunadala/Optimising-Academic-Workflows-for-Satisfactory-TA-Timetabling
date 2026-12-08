import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../auth/AuthContext';
import { authApi } from '../../api/auth';
import { Button } from '../../components/common/Button';
import { Alert } from '../../components/common/Alert';
import {
  Mail,
  Lock,
  LogIn,
  UserPlus,
  ArrowRight,
} from 'lucide-react';
import { ApiError } from '../../types';

type AdminAuthMode = 'LOGIN' | 'REGISTER';

export const AdminLoginPage: React.FC = () => {
  const navigate = useNavigate();
  const { setAuthSession } = useAuth();

  const [mode, setMode] = useState<AdminAuthMode>('LOGIN');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const switchMode = (nextMode: AdminAuthMode) => {
    setMode(nextMode);
    setPassword('');
    setConfirmPassword('');
    setError(null);
    setSuccessMessage(null);
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();

    setError(null);
    setSuccessMessage(null);

    if (!email.trim() || !email.includes('@')) {
      setError('Please provide a valid administrative email address.');
      return;
    }

    if (!password) {
      setError('Please enter your password.');
      return;
    }

    setIsLoading(true);

    try {
      const tokenData = await authApi.adminLogin(email, password);

      setAuthSession(tokenData);

      navigate('/admin', { replace: true });
    } catch (err) {
      const apiErr = err as ApiError;

      setError(
        apiErr.message ||
          'Unable to sign in. Please verify your email and password.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();

    setError(null);
    setSuccessMessage(null);

    if (!email.trim() || !email.includes('@')) {
      setError('Please provide a valid administrative email address.');
      return;
    }

    if (!password) {
      setError('Please create a password.');
      return;
    }

    if (password.length < 6) {
      setError('Password must contain at least 6 characters.');
      return;
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setIsLoading(true);

    try {
      await authApi.adminRegister(email, password);

      setPassword('');
      setConfirmPassword('');
      setSuccessMessage(
        'Admin account created successfully. You can now sign in with your email and password.'
      );
      setMode('LOGIN');
    } catch (err) {
      const apiErr = err as ApiError;

      setError(
        apiErr.message ||
          'Unable to create the admin account. Please try again.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div>
      <div className="mb-6">
        <h3 className="text-lg font-bold text-slate-900">
          {mode === 'LOGIN' ? 'Admin Login' : 'Admin Registration'}
        </h3>

        <p className="text-xs text-slate-500 mt-1">
          {mode === 'LOGIN'
            ? 'Sign in using your administrative email address and password.'
            : 'Create a new administrator account using your email address and password.'}
        </p>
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

      {successMessage && (
        <Alert type="success" className="mb-4">
          {successMessage}
        </Alert>
      )}

      {/* Login / Registration Toggle */}
      <div className="grid grid-cols-2 p-1 bg-slate-100 rounded-lg mb-6">
        <button
          type="button"
          onClick={() => switchMode('LOGIN')}
          className={`py-2 text-center text-xs font-semibold rounded-md transition-colors ${
            mode === 'LOGIN'
              ? 'bg-white text-slate-900 shadow-xs'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          Login
        </button>

        <button
          type="button"
          onClick={() => switchMode('REGISTER')}
          className={`py-2 text-center text-xs font-semibold rounded-md transition-colors ${
            mode === 'REGISTER'
              ? 'bg-white text-slate-900 shadow-xs'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          Register
        </button>
      </div>

      <form
        onSubmit={mode === 'LOGIN' ? handleLogin : handleRegister}
        className="space-y-4"
      >
        {/* Email */}
        <div>
          <label
            htmlFor="admin-email"
            className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1"
          >
            Admin Email Address
          </label>

          <div className="relative rounded-lg shadow-xs">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
              <Mail className="w-4 h-4" />
            </div>

            <input
              id="admin-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="admin@univ.edu"
              className="block w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500 transition-colors"
            />
          </div>
        </div>

        {/* Password */}
        <div>
          <label
            htmlFor="admin-password"
            className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1"
          >
            Password
          </label>

          <div className="relative rounded-lg shadow-xs">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
              <Lock className="w-4 h-4" />
            </div>

            <input
              id="admin-password"
              type="password"
              required
              autoComplete={
                mode === 'LOGIN' ? 'current-password' : 'new-password'
              }
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={
                mode === 'LOGIN'
                  ? 'Enter your password'
                  : 'Create a password'
              }
              className="block w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500 transition-colors"
            />
          </div>
        </div>

        {/* Confirm Password */}
        {mode === 'REGISTER' && (
          <div>
            <label
              htmlFor="admin-confirm-password"
              className="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1"
            >
              Confirm Password
            </label>

            <div className="relative rounded-lg shadow-xs">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400">
                <Lock className="w-4 h-4" />
              </div>

              <input
                id="admin-confirm-password"
                type="password"
                required
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Confirm your password"
                className="block w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500 transition-colors"
              />
            </div>
          </div>
        )}

        <Button
          type="submit"
          variant="primary"
          className="w-full"
          isLoading={isLoading}
          icon={
            mode === 'LOGIN' ? (
              <LogIn className="w-4 h-4" />
            ) : (
              <UserPlus className="w-4 h-4" />
            )
          }
        >
          {mode === 'LOGIN' ? 'Login to Admin Portal' : 'Create Admin Account'}
        </Button>
      </form>

      <div className="mt-5 text-center">
        <button
          type="button"
          onClick={() =>
            switchMode(mode === 'LOGIN' ? 'REGISTER' : 'LOGIN')
          }
          className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700 transition-colors"
        >
          {mode === 'LOGIN'
            ? 'Need an admin account? Register here'
            : 'Already have an account? Login here'}
          <ArrowRight className="w-3 h-3" />
        </button>
      </div>
    </div>
  );
};