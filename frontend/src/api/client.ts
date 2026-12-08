import axios, { AxiosError } from 'axios';
import { ApiError } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to attach bearer token
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('auth_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor to normalize errors
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ detail?: any; message?: string }>) => {
    let status = 500;
    let message = 'An unexpected server error occurred. Please try again.';
    let details: any = undefined;

    if (error.response) {
      status = error.response.status;
      const data = error.response.data;

      if (typeof data?.detail === 'string') {
        message = data.detail;
      } else if (Array.isArray(data?.detail)) {
        // FastAPI 422 validation errors
        details = data.detail;
        message = data.detail.map((d: any) => `${d.loc?.join('.')}: ${d.msg}`).join(', ') || 'Validation error';
      } else if (data?.message) {
        message = data.message;
      } else if (status === 401) {
        message = 'Authentication token expired or session invalid. Please log in again.';
        if (typeof window !== 'undefined' && !window.location.pathname.includes('/login')) {
          localStorage.removeItem('auth_token');
          localStorage.removeItem('auth_role');
          localStorage.removeItem('auth_email');
          localStorage.removeItem('auth_user_id');
        }
      } else if (status === 403) {
        message = 'You do not have permission to perform this action.';
      } else if (status === 404) {
        message = 'Requested resource not found.';
      } else if (status === 409) {
        message = 'Operation conflict or dependency constraint violated.';
      }
    } else if (error.request) {
      message = 'Network error: Unable to reach the backend server. Please verify backend is running.';
    }

    const normalizedError: ApiError = {
      status,
      message,
      details,
    };

    return Promise.reject(normalizedError);
  }
);

