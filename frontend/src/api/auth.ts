import { apiClient } from './client';
import {
  AdminOtpResponse,
  TokenResponse,
  UserProfileResponse,
} from '../types';

export const authApi = {
  // Legacy Admin OTP flow
  requestAdminOtp: async (email: string): Promise<AdminOtpResponse> => {
    const response = await apiClient.post<AdminOtpResponse>(
      '/auth/admin/request-otp',
      {
        email: email.trim().toLowerCase(),
      }
    );

    return response.data;
  },

  // Legacy Admin OTP flow
  verifyAdminOtp: async (
    email: string,
    otp: string
  ): Promise<TokenResponse> => {
    const response = await apiClient.post<TokenResponse>(
      '/auth/admin/verify-otp',
      {
        email: email.trim().toLowerCase(),
        otp: otp.trim(),
      }
    );

    return response.data;
  },

  // Admin Registration
  adminRegister: async (
    email: string,
    password: string
  ): Promise<TokenResponse> => {
    const response = await apiClient.post<TokenResponse>(
      '/auth/admin/register',
      {
        email: email.trim().toLowerCase(),
        password,
      }
    );

    return response.data;
  },

  // Admin Login
  adminLogin: async (
    email: string,
    password: string
  ): Promise<TokenResponse> => {
    const response = await apiClient.post<TokenResponse>(
      '/auth/admin/login',
      {
        email: email.trim().toLowerCase(),
        password,
      }
    );

    return response.data;
  },

  // Student Registration
  studentRegister: async (
    registrationNumber: string,
    password: string
  ): Promise<TokenResponse> => {
    const response = await apiClient.post<TokenResponse>(
      '/auth/student/register',
      {
        registration_number: registrationNumber.trim().toUpperCase(),
        password,
      }
    );

    return response.data;
  },

  // Student Login
  studentLogin: async (
    registrationNumber: string,
    password: string
  ): Promise<TokenResponse> => {
    const response = await apiClient.post<TokenResponse>(
      '/auth/student/login',
      {
        registration_number: registrationNumber.trim().toUpperCase(),
        password,
      }
    );

    return response.data;
  },

  // Current authenticated user
  getCurrentUser: async (): Promise<UserProfileResponse> => {
    const response = await apiClient.get<UserProfileResponse>('/auth/me');

    return response.data;
  },
};