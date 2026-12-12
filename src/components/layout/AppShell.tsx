import React, { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bell,
  BookOpenCheck,
  ClipboardCheck,
  Clock,
  FileSearch,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  ScanLine,
  ScrollText,
  User as UserIcon,
  Users,
  X,
} from 'lucide-react';
import { useAppMode } from '../../contexts/AppModeContext';
import { useAuth } from '../../contexts/AuthContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { notificationService } from '../../services/notificationService';
import type { NotificationItem, UserRole } from '../../types';
import { formatDateTime, formatRoleLabel } from '../../utils/formatters';
import { Button } from '../common/Button';
import { DemoModeBanner, useToast } from '../common/Feedback';
import { Modal } from '../common/Modal';

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
}

const PORTAL_NAV: Record<UserRole, NavItem[]> = {
  officer: [
    {
      label: 'Officer Dashboard',
      to: '/officer/dashboard',
      icon: <LayoutDashboard className="h-4 w-4" />,
    },
    {
      label: 'New Inspection',
      to: '/officer/new-inspection',
      icon: <ScanLine className="h-4 w-4" />,
    },
    {
      label: 'Inspection History',
      to: '/officer/history',
      icon: <History className="h-4 w-4" />,
    },
  ],
  shopkeeper: [
    {
      label: 'Shopkeeper Dashboard',
      to: '/shopkeeper/dashboard',
      icon: <LayoutDashboard className="h-4 w-4" />,
    },
    {
      label: 'Product Inventory',
      to: '/shopkeeper/inventory',
      icon: <Package className="h-4 w-4" />,
    },
    {
      label: 'Expiry Monitoring',
      to: '/shopkeeper/expiry',
      icon: <Clock className="h-4 w-4" />,
    },
    {
      label: 'Inspection Records',
      to: '/shopkeeper/inspections',
      icon: <ClipboardCheck className="h-4 w-4" />,
    },
  ],
  admin: [
    {
      label: 'Admin Dashboard',
      to: '/admin/dashboard',
      icon: <LayoutDashboard className="h-4 w-4" />,
    },
    {
      label: 'User Management',
      to: '/admin/users',
      icon: <Users className="h-4 w-4" />,
    },
    {
      label: 'Regulatory Rules',
      to: '/admin/rules',
      icon: <BookOpenCheck className="h-4 w-4" />,
    },
    {
      label: 'Inspection Overview',
      to: '/admin/inspections',
      icon: <FileSearch className="h-4 w-4" />,
    },
    {
      label: 'Audit Logs',
      to: '/admin/audit-logs',
      icon: <ScrollText className="h-4 w-4" />,
    },
  ],
};

export const AppShell: React.FC = () => {
  const { user, logout, switchModeAndLogout } = useAuth();
  const { mode, demoEnabled } = useAppMode();
  const demoStore = useDemoStore();
  const { pushToast } = useToast();
  const location = useLocation();
  const navigate = useNavigate();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [logoutModalOpen, setLogoutModalOpen] = useState(false);
  const [liveNotifications, setLiveNotifications] = useState<NotificationItem[]>([]);

  useEffect(() => {
    setMobileOpen(false);
    setNotifOpen(false);
    setProfileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (mode === 'live' && user) {
      notificationService
        .listNotifications()
        .then(setLiveNotifications)
        .catch(() => setLiveNotifications([]));
    }
  }, [mode, user]);

  const notifications =
    mode === 'demo' ? demoStore.notifications : liveNotifications;
  const unreadCount = notifications.filter((n) => !n.read).length;

  const navItems = user ? PORTAL_NAV[user.role] : [];

  const handleMarkRead = async (n: NotificationItem) => {
    if (mode === 'demo') {
      demoStore.markNotificationRead(n.id);
    } else {
      try {
        await notificationService.markAsRead(n.id);
        setLiveNotifications((prev) =>
          prev.map((item) => (item.id === n.id ? { ...item, read: true } : item))
        );
      } catch {
        // Ignore silent failure
      }
    }
    if (n.link) {
      navigate(n.link);
      setNotifOpen(false);
    }
  };

  const handleMarkAllRead = async () => {
    if (mode === 'demo') {
      demoStore.markAllNotificationsRead();
    } else {
      try {
        await notificationService.markAllRead();
        setLiveNotifications((prev) => prev.map((item) => ({ ...item, read: true })));
      } catch {
        // Ignore
      }
    }
  };

  const confirmLogout = () => {
    setLogoutModalOpen(false);
    logout();
    pushToast('Signed Out', 'Your SmartPack session has ended.', 'info');
    navigate('/login', { replace: true });
  };

  if (!user) return null;

  return (
    <div className="min-h-screen bg-ivory text-charcoal">
      <header className="sticky top-0 z-30 border-b border-sand bg-cream/95 backdrop-blur-sm">
        <div className="mx-auto flex h-[72px] w-full max-w-[1200px] items-center justify-between gap-6 px-4 sm:px-6">
          <Link to={navItems[0]?.to || '/'} className="shrink-0 font-serif text-2xl font-bold tracking-[0.08em] text-mahogany whitespace-nowrap">
            SmartPack
          </Link>

          <nav aria-label="Portal Navigation" className="hidden flex-1 items-center justify-center gap-1 lg:flex">
            {[...navItems, { label: 'Profile', to: '/profile', icon: null }].map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `whitespace-nowrap rounded-full px-4 py-2 text-sm font-medium transition-colors duration-200 ${
                    isActive ? 'bg-burntOrange text-cream' : 'text-charcoal hover:bg-vanilla'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <button
            type="button"
            onClick={() => setMobileOpen((o) => !o)}
            aria-label="Toggle navigation menu"
            className="ml-auto inline-flex rounded border border-sand bg-vanilla p-2 text-mahogany lg:hidden"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>

          {/* Right Utilities: Notifications & Profile */}
          <div className="flex shrink-0 items-center gap-2.5">
            {/* Notification Dropdown */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setNotifOpen((o) => !o);
                  setProfileOpen(false);
                }}
                aria-label="Open notifications"
                className="relative inline-flex h-9 w-9 items-center justify-center rounded border border-sand bg-ivory text-mahogany transition-colors hover:border-burntOrange hover:bg-vanilla"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-burntOrange px-1 text-[10px] font-bold text-cream">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-md border border-sand bg-cream shadow-elevated z-40">
                  <div className="flex items-center justify-between border-b border-sand bg-vanilla/60 px-4 py-2.5">
                    <span className="text-xs font-semibold uppercase tracking-wider text-mahogany">
                      Notifications ({unreadCount} unread)
                    </span>
                    {unreadCount > 0 && (
                      <button
                        type="button"
                        onClick={handleMarkAllRead}
                        className="text-xs font-medium text-terracotta hover:underline"
                      >
                        Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-80 overflow-y-auto divide-y divide-sand">
                    {notifications.length === 0 ? (
                      <p className="p-4 text-center text-xs text-charcoal/70">
                        No notifications available.
                      </p>
                    ) : (
                      notifications.map((n) => (
                        <button
                          key={n.id}
                          type="button"
                          onClick={() => handleMarkRead(n)}
                          className={`w-full text-left px-4 py-3 transition-colors hover:bg-vanilla/50 ${
                            !n.read ? 'bg-ivory/70' : ''
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-xs font-semibold text-mahogany">
                              {n.title}
                            </p>
                            {!n.read && (
                              <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-burntOrange" />
                            )}
                          </div>
                          <p className="mt-0.5 text-xs text-charcoal/80">{n.message}</p>
                          <p className="mt-1 text-[10px] text-charcoal/55">
                            {formatDateTime(n.created_at)}
                          </p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Profile Menu */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setProfileOpen((o) => !o);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-2.5 rounded border border-sand bg-ivory px-2.5 py-1.5 text-left transition-colors hover:border-burntOrange hover:bg-vanilla"
              >
                <div className="flex h-6 w-6 items-center justify-center rounded bg-terracotta text-xs font-bold text-cream">
                  {user.full_name.charAt(0)}
                </div>
                <div className="hidden sm:block leading-tight">
                  <p className="text-xs font-semibold text-mahogany">{user.full_name}</p>
                  <p className="text-[10px] text-charcoal/65">
                    {formatRoleLabel(user.role)}
                  </p>
                </div>
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-64 rounded-md border border-sand bg-cream p-2 shadow-elevated z-40">
                  <div className="border-b border-sand px-3 py-2">
                    <p className="text-xs font-semibold text-mahogany">{user.full_name}</p>
                    <p className="text-[11px] text-charcoal/70 truncate">{user.email}</p>
                  </div>
                  <div className="py-1.5 space-y-1">
                    <Link
                      to="/profile"
                      className="flex items-center gap-2 rounded px-3 py-1.5 text-xs font-medium text-mahogany hover:bg-vanilla"
                    >
                      <UserIcon className="h-3.5 w-3.5" />
                      <span>Profile &amp; Mode Settings</span>
                    </Link>
                    {demoEnabled && (
                    <button
                      type="button"
                      onClick={() => {
                        const next = mode === 'demo' ? 'live' : 'demo';
                        switchModeAndLogout(next);
                        navigate('/login');
                      }}
                      className="flex w-full items-center gap-2 rounded px-3 py-1.5 text-left text-xs font-medium text-mahogany hover:bg-vanilla"
                    >
                      <Activity className="h-3.5 w-3.5 text-burntOrange" />
                      <span>
                        Switch to {mode === 'demo' ? 'Live Mode' : 'Demo Mode'}
                      </span>
                    </button>
                    )}
                    <button
                      type="button"
                      onClick={() => {
                        setProfileOpen(false);
                        setLogoutModalOpen(true);
                      }}
                      className="flex w-full items-center gap-2 rounded px-3 py-1.5 text-left text-xs font-medium text-status-violation hover:bg-status-violationBg"
                    >
                      <LogOut className="h-3.5 w-3.5" />
                      <span>Sign Out</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
        {mobileOpen && (
          <nav className="border-t border-sand bg-cream px-4 py-3 lg:hidden" aria-label="Mobile navigation">
            {[...navItems, { label: 'Profile', to: '/profile', icon: null }].map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `block rounded px-4 py-3 text-sm font-medium ${isActive ? 'bg-burntOrange text-cream' : 'text-charcoal'}`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        )}
      </header>

      <DemoModeBanner />

      <main className="mx-auto w-full max-w-[1200px] px-4 py-12 sm:px-6 space-y-12">
        <Outlet />
      </main>

      {/* Logout Confirmation Modal */}
      <Modal
        open={logoutModalOpen}
        onClose={() => setLogoutModalOpen(false)}
        title="Sign Out of SmartPack?"
        subtitle="Your active session will be closed."
        footer={
          <>
            <Button variant="secondary" onClick={() => setLogoutModalOpen(false)}>
              Stay Signed In
            </Button>
            <Button variant="destructive" onClick={confirmLogout}>
              Confirm Sign Out
            </Button>
          </>
        }
      >
        <p className="text-sm text-charcoal/85">
          You are currently signed in as <strong>{user.full_name}</strong> (
          {formatRoleLabel(user.role)}) in{' '}
          <strong>{mode === 'demo' ? 'Demo Mode' : 'Live Mode'}</strong>.
        </p>
      </Modal>
    </div>
  );
};
