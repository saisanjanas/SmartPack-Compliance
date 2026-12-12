import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { Skeleton } from '../components/common/Feedback';
import { useAuth } from '../contexts/AuthContext';
import type { UserRole } from '../types';

export function defaultHomeForRole(role: UserRole): string {
  switch (role) {
    case 'officer':
      return '/officer/dashboard';
    case 'shopkeeper':
      return '/shopkeeper/dashboard';
    case 'admin':
      return '/admin/dashboard';
  }
}

export const ProtectedRoute: React.FC<{ allowedRoles?: UserRole[] }> = ({
  allowedRoles,
}) => {
  const { user, loading, isAuthenticated } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-ivory p-8">
        <div className="w-full max-w-md space-y-3">
          <Skeleton className="h-8 w-2/3" />
          <Skeleton className="h-32 w-full" />
        </div>
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={defaultHomeForRole(user.role)} replace />;
  }

  return <Outlet />;
};
