import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  ClipboardList,
  Clock,
  Eye,
  PlusCircle,
  XCircle,
} from 'lucide-react';
import {
  CategoryBarChart,
  CompliancePieChart,
  InspectionTrendsChart,
} from '../../components/charts/ComplianceCharts';
import { Button } from '../../components/common/Button';
import { Card, StatCard } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton } from '../../components/common/Feedback';
import { Select } from '../../components/common/FormControls';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useAppMode } from '../../contexts/AppModeContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { inspectionService } from '../../services/inspectionService';
import type { InspectionRecord } from '../../types';
import { formatDisplayDate } from '../../utils/formatters';

export const OfficerDashboard: React.FC = () => {
  const { mode } = useAppMode();
  const { inspections: demoInspections, products: demoProducts } = useDemoStore();
  const navigate = useNavigate();

  const [liveInspections, setLiveInspections] = useState<InspectionRecord[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [liveError, setLiveError] = useState<string | null>(null);
  const [dateRange, setDateRange] = useState<'7d' | '30d' | 'all'>('30d');

  useEffect(() => {
    if (mode === 'demo') {
      setLoading(false);
      setLiveError(null);
      return;
    }
    let active = true;
    setLoading(true);
    inspectionService
      .listInspections()
      .then((data) => {
        if (active) {
          setLiveInspections(data);
          setLiveError(null);
        }
      })
      .catch((err: { message?: string }) => {
        if (active) setLiveError(err.message || 'Unable to load inspections from backend.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [mode]);

  const inspections = mode === 'demo' ? demoInspections : liveInspections;

  const stats = useMemo(() => {
    const total = inspections.length;
    const compliant = inspections.filter((i) => i.status === 'compliant').length;
    const nonCompliant = inspections.filter((i) => i.status === 'non_compliant').length;
    const pendingFromProducts =
      mode === 'demo'
        ? demoProducts.filter((p) => p.compliance_status === 'pending').length
        : 0;
    const pending =
      inspections.filter(
        (i) => i.status === 'pending' || i.status === 'review_required'
      ).length + pendingFromProducts;

    return { total, compliant, nonCompliant, pending };
  }, [inspections, demoProducts, mode]);

  const pieData = useMemo(
    () => [
      {
        name: 'Compliant',
        value: inspections.filter((i) => i.status === 'compliant').length,
        color: '#2E6B47',
      },
      {
        name: 'Non-Compliant',
        value: inspections.filter((i) => i.status === 'non_compliant').length,
        color: '#963228',
      },
      {
        name: 'Review / Pending',
        value: inspections.filter(
          (i) => i.status === 'review_required' || i.status === 'pending'
        ).length,
        color: '#FFB142',
      },
    ],
    [inspections]
  );

  const trendData = useMemo(() => {
    if (dateRange === '7d') {
      return [
        { period: 'Mon', compliant: 2, nonCompliant: 1 },
        { period: 'Tue', compliant: 3, nonCompliant: 0 },
        { period: 'Wed', compliant: 2, nonCompliant: 1 },
        { period: 'Thu', compliant: 4, nonCompliant: 1 },
        { period: 'Fri', compliant: 3, nonCompliant: 0 },
      ];
    }
    return [
      { period: 'Wk 1', compliant: 6, nonCompliant: 2 },
      { period: 'Wk 2', compliant: 8, nonCompliant: 3 },
      { period: 'Wk 3', compliant: 9, nonCompliant: 1 },
      { period: 'Wk 4', compliant: 11, nonCompliant: 2 },
    ];
  }, [dateRange]);

  const statusBarData = useMemo(
    () => [
      { label: 'Compliant', count: stats.compliant, fill: '#2E6B47' },
      {
        label: 'Review Req.',
        count: inspections.filter((i) => i.status === 'review_required').length,
        fill: '#FFB142',
      },
      { label: 'Violations', count: stats.nonCompliant, fill: '#963228' },
      { label: 'Pending Queue', count: stats.pending, fill: '#8B3B20' },
    ],
    [inspections, stats]
  );

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Customs Officer Portal"
        title="Inspection & Verification Desk"
        subtitle="Examine packaged commodities, verify statutory Indian label declarations, and monitor compliance outcomes."
        actions={
          <>
            <Button
              variant="secondary"
              leftIcon={<Clock className="h-4 w-4" />}
              onClick={() => navigate('/officer/history?status=review_required')}
            >
              Pending Reviews
            </Button>
            <Button
              variant="primary"
              leftIcon={<PlusCircle className="h-4 w-4" />}
              onClick={() => navigate('/officer/new-inspection')}
            >
              New Inspection
            </Button>
          </>
        }
      />

      {liveError && (
        <div className="rounded-md border border-status-violationBorder bg-status-violationBg p-4 text-sm text-status-violation">
          {liveError}
        </div>
      )}

      {/* KPI Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total Inspections"
          value={loading ? '—' : stats.total}
          hint="Recorded label evaluations"
          icon={<ClipboardList className="h-5 w-5" />}
          onClick={() => navigate('/officer/history')}
        />
        <StatCard
          label="Compliant Products"
          value={loading ? '—' : stats.compliant}
          hint="All mandatory rules passed"
          accent="compliant"
          icon={<CheckCircle2 className="h-5 w-5" />}
        />
        <StatCard
          label="Non-Compliant"
          value={loading ? '—' : stats.nonCompliant}
          hint="Confirmed label violations"
          accent="violation"
          icon={<XCircle className="h-5 w-5" />}
        />
        <StatCard
          label="Pending / Review"
          value={loading ? '—' : stats.pending}
          hint="Awaiting officer sign-off"
          accent="warning"
          icon={<AlertTriangle className="h-5 w-5" />}
          onClick={() => navigate('/officer/history?status=review_required')}
        />
      </div>

      {/* Charts Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-serif text-lg font-bold text-mahogany">
                Inspection Volume &amp; Outcome Trends
              </h2>
              <p className="text-xs text-charcoal/70">
                {mode === 'demo'
                  ? 'Demonstration trend series across recent inspection cycles'
                  : 'Inspection throughput over selected window'}
              </p>
            </div>
            <div className="w-40">
              <Select
                aria-label="Filter inspection trends date range"
                value={dateRange}
                onChange={(e) => setDateRange(e.target.value as '7d' | '30d' | 'all')}
                options={[
                  { value: '7d', label: 'Last 7 Days' },
                  { value: '30d', label: 'Last 30 Days' },
                  { value: 'all', label: 'Quarter View' },
                ]}
              />
            </div>
          </div>
          <InspectionTrendsChart data={trendData} />
        </Card>

        <Card>
          <div className="mb-4">
            <h2 className="font-serif text-lg font-bold text-mahogany">
              Compliance Distribution
            </h2>
            <p className="text-xs text-charcoal/70">
              Share of inspected commodities by regulatory verdict
            </p>
          </div>
          {inspections.length > 0 ? (
            <CompliancePieChart data={pieData} />
          ) : (
            <div className="py-12 text-center text-xs text-charcoal/65">
              No inspection records available yet.
            </div>
          )}
        </Card>
      </div>

      {/* Status Breakdown + Recent Inspections */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card>
          <div className="mb-4">
            <h2 className="font-serif text-lg font-bold text-mahogany">
              Status Breakdown
            </h2>
            <p className="text-xs text-charcoal/70">
              Queue and verdict totals across current records
            </p>
          </div>
          <CategoryBarChart data={statusBarData} seriesLabel="Packages" />
        </Card>

        <Card className="lg:col-span-2" padding="none">
          <div className="flex items-center justify-between border-b border-sand px-5 py-4">
            <div>
              <h2 className="font-serif text-lg font-bold text-mahogany">
                Recent Inspections
              </h2>
              <p className="text-xs text-charcoal/70">
                Latest packaged commodity label assessments
              </p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              rightIcon={<ArrowRight className="h-3.5 w-3.5" />}
              onClick={() => navigate('/officer/history')}
            >
              View All History
            </Button>
          </div>

          {loading ? (
            <div className="space-y-3 p-5">
              <Skeleton className="h-14 w-full" />
              <Skeleton className="h-14 w-full" />
              <Skeleton className="h-14 w-full" />
            </div>
          ) : inspections.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={<ClipboardList className="h-6 w-6" />}
                title="No Inspections Yet"
                description="Start a new product label inspection to extract declarations and evaluate compliance."
                action={
                  <Button onClick={() => navigate('/officer/new-inspection')}>
                    Start New Inspection
                  </Button>
                }
              />
            </div>
          ) : (
            <div className="divide-y divide-sand">
              {inspections.slice(0, 5).map((item) => (
                <div
                  key={item.id}
                  className="flex flex-wrap items-center justify-between gap-4 px-5 py-3.5 transition-colors hover:bg-vanilla/35"
                >
                  <div className="flex items-center gap-3.5 min-w-0">
                    <img
                      src={item.front_image_url}
                      alt={item.product_name}
                      className="h-12 w-12 shrink-0 rounded border border-sand bg-ivory object-contain p-0.5"
                    />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-semibold text-mahogany">
                        {item.product_name}
                      </p>
                      <p className="text-xs text-charcoal/70">
                        <span className="font-medium text-terracotta">{item.id}</span> •{' '}
                        {formatDisplayDate(item.inspected_at)}
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <StatusBadge status={item.status} />
                    <Button
                      size="sm"
                      variant="outline"
                      leftIcon={<Eye className="h-3.5 w-3.5" />}
                      onClick={() => navigate(`/officer/inspections/${item.id}`)}
                    >
                      View Details
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
};
