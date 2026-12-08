import React, { createContext, useContext, useState, useEffect } from 'react';
import { UserRole, TokenResponse } from '../types';
import { authApi } from '../api/auth';

interface AuthState {
  isAuthenticated: boolean;
  role: UserRole | null;
  userEmail: string | null;
  userId: string | null;
  studentId: string | null;
  registrationNumber: string | null;
  isLoading: boolean;
}

interface AuthContextType extends AuthState {
  setAuthSession: (tokenData: TokenResponse) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [state, setState] = useState<AuthState>({
    isAuthenticated: false,
    role: null,
    userEmail: null,
    userId: null,
    studentId: null,
    registrationNumber: null,
    isLoading: true,
  });

  useEffect(() => {
    const initializeAuth = async () => {
      const token = localStorage.getItem('auth_token');
      const savedRole = localStorage.getItem('auth_role') as UserRole | null;
      const savedEmail = localStorage.getItem('auth_email');
      const savedUserId = localStorage.getItem('auth_user_id');
      const savedStudentId = localStorage.getItem('auth_student_id');
      const savedRegNo = localStorage.getItem('auth_reg_no');

      if (!token) {
        setState({
          isAuthenticated: false,
          role: null,
          userEmail: null,
          userId: null,
          studentId: null,
          registrationNumber: null,
          isLoading: false,
        });
        return;
      }

      try {
        const user = await authApi.getCurrentUser();
        if (user && user.is_active) {
          setState({
            isAuthenticated: true,
            role: user.role,
            userEmail: user.email,
            userId: user.id,
            studentId: savedStudentId,
            registrationNumber: savedRegNo,
            isLoading: false,
          });
        } else {
          clearStorage();
          setState({
            isAuthenticated: false,
            role: null,
            userEmail: null,
            userId: null,
            studentId: null,
            registrationNumber: null,
            isLoading: false,
          });
        }
      } catch {
        clearStorage();
        setState({
          isAuthenticated: false,
          role: null,
          userEmail: null,
          userId: null,
          studentId: null,
          registrationNumber: null,
          isLoading: false,
        });
      }
    };

    initializeAuth();
  }, []);

  const clearStorage = () => {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('auth_role');
    localStorage.removeItem('auth_email');
    localStorage.removeItem('auth_user_id');
    localStorage.removeItem('auth_student_id');
    localStorage.removeItem('auth_reg_no');
  };

  const setAuthSession = (tokenData: TokenResponse) => {
    localStorage.setItem('auth_token', tokenData.access_token);
    localStorage.setItem('auth_role', tokenData.role);
    localStorage.setItem('auth_email', tokenData.email);
    localStorage.setItem('auth_user_id', tokenData.user_id);
    if (tokenData.student_id) {
      localStorage.setItem('auth_student_id', tokenData.student_id);
    }
    if (tokenData.registration_number) {
      localStorage.setItem('auth_reg_no', tokenData.registration_number);
    }

    setState({
      isAuthenticated: true,
      role: tokenData.role,
      userEmail: tokenData.email,
      userId: tokenData.user_id,
      studentId: tokenData.student_id || null,
      registrationNumber: tokenData.registration_number || null,
      isLoading: false,
    });
  };

  const logout = () => {
    clearStorage();
    setState({
      isAuthenticated: false,
      role: null,
      userEmail: null,
      userId: null,
      studentId: null,
      registrationNumber: null,
      isLoading: false,
    });
  };

  return (
    <AuthContext.Provider value={{ ...state, setAuthSession, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

