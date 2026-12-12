import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, CheckCircle2, Clock, Eye, XCircle } from 'lucide-react';
import { CategoryBarChart } from '../../components/charts/ComplianceCharts';
import { Button } from '../../components/common/Button';
import { Card, StatCard } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton } from '../../components/common/Feedback';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useAppMode } from '../../contexts/AppModeContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { expiryService } from '../../services/expiryService';
import type { ExpiryBucket, ExpiryRecord } from '../../types';
import {
  formatDisplayDate,
  getDaysRemaining,
  getExpiryBucket,
} from '../../utils/formatters';

const BUCKETS: Array<{ key: ExpiryBucket; title: string; subtitle: string }> = [
  {
    key: 'expired',
    title: 'Expired Inventory',
    subtitle: 'Remove immediately from retail shelves.',
  },
  {
    key: 'within_7_days',
    title: 'Expiring Within 7 Days',
    subtitle: 'Critical clearance or markdown window.',
  },
  {
    key: 'within_30_days',
    title: 'Expiring Within 30 Days',
    subtitle: 'Plan stock rotation (FEFO).',
  },
  {
    key: 'safe',
    title: 'Safe Inventory (> 30 Days)',
    subtitle: 'Healthy remaining shelf-life.',
  },
];

export const ExpiryMonitoringPage: React.FC = () => {
  const { mode } = useAppMode();
  const { products: demoProducts } = useDemoStore();
  const navigate = useNavigate();

  const [liveRecords, setLiveRecords] = useState<ExpiryRecord[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [activeBucket, setActiveBucket] = useState<ExpiryBucket | 'all'>('all');

  useEffect(() => {
    if (mode === 'demo') {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    expiryService
      .getExpiryInventory()
      .then((res) => active && setLiveRecords(res))
      .catch(() => active && setLiveRecords([]))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [mode]);

  const records: ExpiryRecord[] = useMemo(() => {
    if (mode === 'live') return liveRecords;
    return demoProducts
      .map((p) => {
        const days = getDaysRemaining(p.expiry_date);
        return {
          product_id: p.id,
          product_name: p.name,
          brand: p.brand,
          category: p.category,
          batch_number: p.batch_number,
          quantity: p.quantity,
          manufacturing_date: p.manufacturing_date,
          expiry_date: p.expiry_date,
          days_remaining: days,
          bucket: getExpiryBucket(days),
          image_url: p.front_image_url,
          compliance_status: p.compliance_status,
        };
      })
      .sort((a, b) => a.days_remaining - b.days_remaining);
  }, [mode, liveRecords, demoProducts]);

  const counts = useMemo(
    () => ({
      expired: records.filter((r) => r.bucket === 'expired').length,
      within_7_days: records.filter((r) => r.bucket === 'within_7_days').length,
      within_30_days: records.filter((r) => r.bucket === 'within_30_days').length,
      safe: records.filter((r) => r.bucket === 'safe').length,
    }),
    [records]
  );

  const chartData = [
    { label: 'Expired', count: counts.expired, fill: '#963228' },
    { label: '≤ 7 Days', count: counts.within_7_days, fill: '#C65A27' },
    { label: '≤ 30 Days', count: counts.within_30_days, fill: '#FFB142' },
    { label: 'Safe', count: counts.safe, fill: '#2E6B47' },
  ];

  const visibleBuckets =
    activeBucket === 'all'
      ? BUCKETS
      : BUCKETS.filter((b) => b.key === activeBucket);

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Shelf-Life Intelligence"
        title="Expiry Monitoring"
        subtitle={
          mode === 'demo'
            ? 'DEMO MODE: Shelf-life classification calculated locally pending Member 3 expiry endpoint.'
            : 'Powered by Member 3 Expiry Monitoring service.'
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Expired"
          value={counts.expired}
          accent="violation"
          icon={<XCircle className="h-5 w-5" />}
          onClick={() =>
            setActiveBucket((b) => (b === 'expired' ? 'all' : 'expired'))
          }
        />
        <StatCard
          label="Within 7 Days"
          value={counts.within_7_days}
          accent="warning"
          icon={<AlertTriangle className="h-5 w-5" />}
          onClick={() =>
            setActiveBucket((b) =>
              b === 'within_7_days' ? 'all' : 'within_7_days'
            )
          }
        />
        <StatCard
          label="Within 30 Days"
          value={counts.within_30_days}
          icon={<Clock className="h-5 w-5" />}
          onClick={() =>
            setActiveBucket((b) =>
              b === 'within_30_days' ? 'all' : 'within_30_days'
            )
          }
        />
        <StatCard
          label="Safe Inventory"
          value={counts.safe}
          accent="compliant"
          icon={<CheckCircle2 className="h-5 w-5" />}
          onClick={() => setActiveBucket((b) => (b === 'safe' ? 'all' : 'safe'))}
        />
      </div>

      {/* Visual Timeline & Distribution */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">
            Expiry Group Distribution
          </h2>
          <p className="mb-3 text-xs text-charcoal/70">
            Click a summary card above to isolate any bucket
          </p>
          <CategoryBarChart data={chartData} seriesLabel="Batches" />
        </Card>

        <Card className="lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-serif text-lg font-bold text-mahogany">
                Visual Shelf-Life Timeline
              </h2>
              <p className="text-xs text-charcoal/70">
                Urgency progress across all monitored product batches
              </p>
            </div>
            {activeBucket !== 'all' && (
              <Button size="sm" variant="secondary" onClick={() => setActiveBucket('all')}>
                Show All Buckets
              </Button>
            )}
          </div>

          <div className="space-y-3">
            {records.map((rec) => {
              const clamped = Math.max(0, Math.min(100, (rec.days_remaining / 180) * 100));
              const barColor =
                rec.bucket === 'expired'
                  ? 'bg-status-violation'
                  : rec.bucket === 'within_7_days'
                  ? 'bg-burntOrange'
                  : rec.bucket === 'within_30_days'
                  ? 'bg-amberGold'
                  : 'bg-status-compliant';

              return (
                <div key={rec.product_id} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-mahogany">
                      {rec.product_name}{' '}
                      <span className="font-mono text-charcoal/65">
                        ({rec.batch_number})
                      </span>
                    </span>
                    <span className="font-medium text-charcoal/80">
                      {rec.days_remaining < 0
                        ? `Expired ${Math.abs(rec.days_remaining)} days ago`
                        : `${rec.days_remaining} days left`}
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-vanilla">
                    <div
                      className={`h-full rounded-full transition-all ${barColor}`}
                      style={{ width: `${rec.days_remaining < 0 ? 100 : Math.max(6, clamped)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      </div>

      {/* Categorised Bucket Lists */}
      {loading ? (
        <Skeleton className="h-48 w-full" />
      ) : records.length === 0 ? (
        <EmptyState
          icon={<Clock className="h-6 w-6" />}
          title="No Expiry Records Available"
          description="Add products with manufacturing and expiry dates to track shelf-life."
        />
      ) : (
        <div className="space-y-5">
          {visibleBuckets.map((b) => {
            const items = records.filter((r) => r.bucket === b.key);
            return (
              <Card key={b.key} padding="none">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand bg-vanilla/50 px-5 py-3.5">
                  <div>
                    <h3 className="font-serif text-base font-bold text-mahogany">
                      {b.title} ({items.length})
                    </h3>
                    <p className="text-xs text-charcoal/70">{b.subtitle}</p>
                  </div>
                  <StatusBadge status={b.key} />
                </div>

                {items.length === 0 ? (
                  <p className="px-5 py-4 text-xs text-charcoal/65">
                    No batches in this category.
                  </p>
                ) : (
                  <div className="divide-y divide-sand">
                    {items.map((item) => (
                      <div
                        key={item.product_id}
                        className="flex flex-wrap items-center justify-between gap-4 px-5 py-3 hover:bg-vanilla/25"
                      >
                        <div className="flex items-center gap-3">
                          <img
                            src={item.image_url}
                            alt={item.product_name}
                            className="h-11 w-11 rounded border border-sand bg-ivory object-contain"
                          />
                          <div>
                            <p className="text-sm font-semibold text-mahogany">
                              {item.product_name}
                            </p>
                            <p className="text-xs text-charcoal/70">
                              Batch{' '}
                              <span className="font-mono font-semibold text-terracotta">
                                {item.batch_number}
                              </span>{' '}
                              • Qty {item.quantity} • Expires{' '}
                              {formatDisplayDate(item.expiry_date)}
                            </p>
                          </div>
                        </div>

                        <div className="flex items-center gap-3">
                          <span className="text-xs font-semibold text-mahogany tabular-nums">
                            {item.days_remaining < 0
                              ? `${Math.abs(item.days_remaining)}d overdue`
                              : `${item.days_remaining}d remaining`}
                          </span>
                          <Button
                            size="sm"
                            variant="outline"
                            leftIcon={<Eye className="h-3.5 w-3.5" />}
                            onClick={() =>
                              navigate(`/shopkeeper/products/${item.product_id}`)
                            }
                          >
                            Inspect SKU
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
};
