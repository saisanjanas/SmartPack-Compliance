import React, { useEffect, useMemo, useState } from 'react';
import { Eye, Users } from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton, useToast } from '../../components/common/Feedback';
import { SearchBar, Select } from '../../components/common/FormControls';
import { Modal } from '../../components/common/Modal';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useAppMode } from '../../contexts/AppModeContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { adminService } from '../../services/adminService';
import type { AccountStatus, User, UserRole } from '../../types';
import { formatDisplayDate, formatRoleLabel } from '../../utils/formatters';

export const UserManagementPage: React.FC = () => {
  const { mode } = useAppMode();
  const demoStore = useDemoStore();
  const { pushToast } = useToast();

  const [liveUsers, setLiveUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState<string>('all');
  const [selectedUser, setSelectedUser] = useState<User | null>(null);

  useEffect(() => {
    if (mode === 'demo') {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    adminService
      .listUsers()
      .then((res) => active && setLiveUsers(res))
      .catch(() => active && setLiveUsers([]))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [mode]);

  const source = mode === 'demo' ? demoStore.users : liveUsers;

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return source.filter((u) => {
      if (roleFilter !== 'all' && u.role !== roleFilter) return false;
      if (!q) return true;
      return (
        u.full_name.toLowerCase().includes(q) ||
        u.email.toLowerCase().includes(q)
      );
    });
  }, [source, search, roleFilter]);

  const handleStatusChange = async (userId: string, status: AccountStatus) => {
    if (mode === 'demo') {
      demoStore.updateUserStatus(userId, status);
      setSelectedUser((prev) => (prev ? { ...prev, status } : prev));
      pushToast('User Status Updated (Demo)', `Account status set to ${status}.`, 'success');
      return;
    }
    try {
      const updated = await adminService.updateUserStatus(userId, status);
      setLiveUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
      setSelectedUser(updated);
      pushToast('User Status Updated', `Status set to ${status}.`, 'success');
    } catch (err: unknown) {
      pushToast(
        'Action Failed',
        (err as { message?: string })?.message || 'Unable to update user status.',
        'error'
      );
    }
  };

  const handleRoleChange = async (userId: string, role: UserRole) => {
    if (mode === 'demo') {
      demoStore.updateUserRole(userId, role);
      setSelectedUser((prev) => (prev ? { ...prev, role } : prev));
      pushToast('User Role Updated (Demo)', `Assigned role ${formatRoleLabel(role)}.`, 'success');
      return;
    }
    try {
      const updated = await adminService.updateUserRole(userId, role);
      setLiveUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
      setSelectedUser(updated);
      pushToast('User Role Updated', `Assigned role ${formatRoleLabel(role)}.`, 'success');
    } catch (err: unknown) {
      pushToast(
        'Role Change Rejected',
        (err as { message?: string })?.message || 'Role update not permitted.',
        'error'
      );
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Access Control"
        title="User Management"
        subtitle="Inspect registered users, manage account verification statuses, and administer authorised roles."
      />

      <Card padding="none">
        <div className="flex flex-wrap items-center gap-3 border-b border-sand bg-vanilla/45 p-4">
          <SearchBar
            value={search}
            onChange={setSearch}
            placeholder="Search by user name or email..."
            className="w-full sm:w-80"
          />
          <div className="w-full sm:w-48">
            <Select
              aria-label="Filter by role"
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
              options={[
                { value: 'all', label: 'All Roles' },
                { value: 'officer', label: 'Customs Officers' },
                { value: 'shopkeeper', label: 'Shopkeepers' },
                { value: 'admin', label: 'Administrators' },
              ]}
            />
          </div>
        </div>

        {loading ? (
          <div className="space-y-3 p-5">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={<Users className="h-6 w-6" />}
              title="No Users Match Filters"
              description="Try clearing your search or role filter."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-sand bg-vanilla/70 text-[11px] font-semibold uppercase tracking-wider text-mahogany">
                <tr>
                  <th className="px-4 py-3">User Name</th>
                  <th className="px-4 py-3">Email</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Registered</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand">
                {filtered.map((u) => (
                  <tr key={u.id} className="hover:bg-vanilla/30">
                    <td className="px-4 py-3 font-semibold text-mahogany">
                      {u.full_name}
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/80">{u.email}</td>
                    <td className="px-4 py-3 text-xs font-medium text-terracotta">
                      {formatRoleLabel(u.role)}
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/75">
                      {formatDisplayDate(u.registered_at)}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={u.status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        leftIcon={<Eye className="h-3.5 w-3.5" />}
                        onClick={() => setSelectedUser(u)}
                      >
                        Manage
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal
        open={Boolean(selectedUser)}
        onClose={() => setSelectedUser(null)}
        title={selectedUser?.full_name || 'User Details'}
        subtitle={selectedUser?.email}
      >
        {selectedUser && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3 rounded border border-sand bg-ivory/70 p-3 text-xs">
              <div>
                <p className="text-mahogany/70 font-semibold uppercase">Registered</p>
                <p className="mt-0.5 font-medium">
                  {formatDisplayDate(selectedUser.registered_at)}
                </p>
              </div>
              <div>
                <p className="text-mahogany/70 font-semibold uppercase">Organization</p>
                <p className="mt-0.5 font-medium">
                  {selectedUser.department || selectedUser.store_name || '—'}
                </p>
              </div>
            </div>

            <Select
              label="Account Status"
              value={selectedUser.status}
              onChange={(e) =>
                void handleStatusChange(
                  selectedUser.id,
                  e.target.value as AccountStatus
                )
              }
              options={[
                { value: 'active', label: 'Active' },
                { value: 'pending', label: 'Pending Approval' },
                { value: 'suspended', label: 'Suspended' },
              ]}
            />

            <Select
              label="Authorised Role Assignment"
              value={selectedUser.role}
              onChange={(e) =>
                void handleRoleChange(selectedUser.id, e.target.value as UserRole)
              }
              options={[
                { value: 'officer', label: 'Customs Officer' },
                { value: 'shopkeeper', label: 'Shopkeeper' },
                { value: 'admin', label: 'Administrator' },
              ]}
            />
          </div>
        )}
      </Modal>
    </div>
  );
};
