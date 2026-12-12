import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Compass } from 'lucide-react';
import { Button } from '../../components/common/Button';
import { EmptyState } from '../../components/common/Feedback';
import { useAuth } from '../../contexts/AuthContext';
import { defaultHomeForRole } from '../../routes/ProtectedRoute';

export const NotFoundPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="flex min-h-[70vh] items-center justify-center p-6">
      <div className="w-full max-w-lg">
        <EmptyState
          icon={<Compass className="h-6 w-6" />}
          title="Page Not Found"
          description="The requested SmartPack route does not exist or has moved."
          action={
            <Button
              onClick={() =>
                navigate(user ? defaultHomeForRole(user.role) : '/login', {
                  replace: true,
                })
              }
            >
              {user ? 'Return to Portal Dashboard' : 'Go to Sign In'}
            </Button>
          }
        />
      </div>
    </div>
  );
};
