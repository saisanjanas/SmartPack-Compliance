import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  CheckCircle2,
  ClipboardList,
  Clock,
  Package,
  ShieldCheck,
  Store,
  Users,
  XCircle,
} from 'lucide-react';
import {
  CategoryBarChart,
  CompliancePieChart,
  InspectionTrendsChart,
} from '../../components/charts/ComplianceCharts';
import { Button } from '../../components/common/Button';
import { Card, StatCard } from '../../components/common/Card';
import { PageHeader } from '../../components/common/Feedback';
import { useAppMode } from '../../contexts/AppModeContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { adminService } from '../../services/adminService';
import { inspectionService } from '../../services/inspectionService';
import { productService } from '../../services/productService';
import type { AuditLogEntry, InspectionRecord, Product, User } from '../../types';
import { formatDateTime } from '../../utils/formatters';

export const AdminDashboard: React.FC = () => {
  const { mode } = useAppMode();
  const demoStore = useDemoStore();
  const navigate = useNavigate();

  const [liveUsers, setLiveUsers] = useState<User[]>([]);
  const [liveProducts, setLiveProducts] = useState<Product[]>([]);
  const [liveInspections, setLiveInspections] = useState<InspectionRecord[]>([]);
  const [liveAudits, setLiveAudits] = useState<AuditLogEntry[]>([]);

  useEffect(() => {
    if (mode !== 'live') return;
    adminService.listUsers().then(setLiveUsers).catch(() => setLiveUsers([]));
    productService.listProducts().then(setLiveProducts).catch(() => setLiveProducts([]));
    inspectionService
      .listInspections()
      .then(setLiveInspections)
      .catch(() => setLiveInspections([]));
    adminService.listAuditLogs().then(setLiveAudits).catch(() => setLiveAudits([]));
  }, [mode]);

  const users = mode === 'demo' ? demoStore.users : liveUsers;
  const products = mode === 'demo' ? demoStore.products : liveProducts;
  const inspections = mode === 'demo' ? demoStore.inspections : liveInspections;
  const auditLogs = mode === 'demo' ? demoStore.auditLogs : liveAudits;

  const stats = useMemo(
    () => ({
      totalUsers: users.length,
      officers: users.filter((u) => u.role === 'officer').length,
      shopkeepers: users.filter((u) => u.role === 'shopkeeper').length,
      totalProducts: products.length,
      totalInspections: inspections.length,
      compliant: products.filter((p) => p.compliance_status === 'compliant').length,
      nonCompliant: products.filter((p) => p.compliance_status === 'non_compliant')
        .length,
      pending: products.filter(
        (p) =>
          p.compliance_status === 'pending' ||
          p.compliance_status === 'review_required'
      ).length,
    }),
    [users, products, inspections]
  );

  const compliancePie = [
    { name: 'Compliant', value: stats.compliant, color: '#2E6B47' },
    { name: 'Non-Compliant', value: stats.nonCompliant, color: '#963228' },
    { name: 'Pending / Review', value: stats.pending, color: '#FFB142' },
  ];

  const roleBar = [
    { label: 'Officers', count: stats.officers, fill: '#8B3B20' },
    { label: 'Shopkeepers', count: stats.shopkeepers, fill: '#C65A27' },
    {
      label: 'Admins',
      count: users.filter((u) => u.role === 'admin').length,
      fill: '#442222',
    },
  ];

  const categoryBar = useMemo(() => {
    const counts: Record<string, number> = {};
    products.forEach((p) => {
      const k = p.category.split('&')[0].trim();
      counts[k] = (counts[k] || 0) + 1;
    });
    return Object.entries(counts).map(([label, count]) => ({ label, count }));
  }, [products]);

  const trendData = [
    { period: 'Wk 1', compliant: 8, nonCompliant: 2 },
    { period: 'Wk 2', compliant: 11, nonCompliant: 3 },
    { period: 'Wk 3', compliant: 14, nonCompliant: 2 },
    { period: 'Wk 4', compliant: 16, nonCompliant: 1 },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Administrator Portal"
        title="Platform Governance & Compliance Oversight"
        subtitle="Monitor registered stakeholders, regulatory rulebooks, platform-wide inspections, and audit trails."
        actions={
          <>
            <Button variant="secondary" onClick={() => navigate('/admin/rules')}>
              Manage Rules
            </Button>
            <Button variant="primary" onClick={() => navigate('/admin/users')}>
              Manage Users
            </Button>
          </>
        }
      />

      {/* 8 Admin KPIs */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Total Registered Users"
          value={stats.totalUsers}
          icon={<Users className="h-5 w-5" />}
          onClick={() => navigate('/admin/users')}
        />
        <StatCard
          label="Customs Officers"
          value={stats.officers}
          icon={<ShieldCheck className="h-5 w-5" />}
        />
        <StatCard
          label="Shopkeepers"
          value={stats.shopkeepers}
          icon={<Store className="h-5 w-5" />}
        />
        <StatCard
          label="Total Products"
          value={stats.totalProducts}
          icon={<Package className="h-5 w-5" />}
        />
        <StatCard
          label="Total Inspections"
          value={stats.totalInspections}
          icon={<ClipboardList className="h-5 w-5" />}
          onClick={() => navigate('/admin/inspections')}
        />
        <StatCard
          label="Compliant Products"
          value={stats.compliant}
          accent="compliant"
          icon={<CheckCircle2 className="h-5 w-5" />}
        />
        <StatCard
          label="Non-Compliant"
          value={stats.nonCompliant}
          accent="violation"
          icon={<XCircle className="h-5 w-5" />}
        />
        <StatCard
          label="Pending Inspections"
          value={stats.pending}
          accent="warning"
          icon={<Clock className="h-5 w-5" />}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">
            Platform Inspection Trends
          </h2>
          <p className="mb-3 text-xs text-charcoal/70">
            Weekly compliance outcomes across inspection desks
          </p>
          <InspectionTrendsChart data={trendData} />
        </Card>

        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">
            Compliance Distribution
          </h2>
          <p className="mb-3 text-xs text-charcoal/70">
            Active SKU compliance status breakdown
          </p>
          <CompliancePieChart data={compliancePie} />
        </Card>

        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">
            User Role Distribution
          </h2>
          <p className="mb-3 text-xs text-charcoal/70">
            Registered accounts by portal access level
          </p>
          <CategoryBarChart data={roleBar} seriesLabel="Accounts" />
        </Card>

        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">
            Product Categories
          </h2>
          <p className="mb-3 text-xs text-charcoal/70">
            Commodity catalog breakdown
          </p>
          <CategoryBarChart data={categoryBar} seriesLabel="Products" />
        </Card>
      </div>

      {/* Recent Platform Activity */}
      <Card padding="none">
        <div className="flex items-center justify-between border-b border-sand px-5 py-4">
          <div>
            <h2 className="font-serif text-lg font-bold text-mahogany">
              Recent Platform Activity
            </h2>
            <p className="text-xs text-charcoal/70">
              {mode === 'demo'
                ? 'Demonstration audit trail events'
                : 'Live backend audit records'}
            </p>
          </div>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => navigate('/admin/audit-logs')}
          >
            Full Audit Log
          </Button>
        </div>

        <div className="divide-y divide-sand">
          {auditLogs.length === 0 ? (
            <p className="px-5 py-6 text-xs text-charcoal/70">
              No audit records returned by backend.
            </p>
          ) : (
            auditLogs.slice(0, 5).map((log) => (
              <div
                key={log.id}
                className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5"
              >
                <div>
                  <p className="text-sm font-semibold text-mahogany">{log.activity}</p>
                  <p className="text-xs text-charcoal/75">
                    {log.user_name} ({log.user_role}) — {log.action_details}
                  </p>
                </div>
                <span className="text-xs text-charcoal/65">
                  {formatDateTime(log.timestamp)}
                </span>
              </div>
            ))
          )}
        </div>
      </Card>
    </div>
  );
};
