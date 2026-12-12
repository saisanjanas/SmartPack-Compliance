import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ClipboardCheck, Download, Eye } from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton } from '../../components/common/Feedback';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useAppMode } from '../../contexts/AppModeContext';
import { useAuth } from '../../contexts/AuthContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { inspectionService } from '../../services/inspectionService';
import type { InspectionRecord } from '../../types';
import { formatDisplayDate } from '../../utils/formatters';
import { downloadInspectionPdfReport } from '../../utils/pdfReport';

export const ShopkeeperInspectionsPage: React.FC = () => {
  const { mode } = useAppMode();
  const { user } = useAuth();
  const { inspections: demoInspections } = useDemoStore();
  const navigate = useNavigate();

  const [liveData, setLiveData] = useState<InspectionRecord[]>([]);
  const [loading, setLoading] = useState(mode === 'live');

  useEffect(() => {
    if (mode === 'demo') {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    inspectionService
      .listInspections()
      .then((res) => active && setLiveData(res))
      .catch(() => active && setLiveData([]))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [mode]);

  const records =
    mode === 'demo'
      ? demoInspections.filter(
          (i) => !i.shopkeeper_id || i.shopkeeper_id === user?.id
        )
      : liveData;

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Store Compliance History"
        title="Shopkeeper Inspection Records"
        subtitle="Review compliance verdicts, violation notes, and downloadable PDF reports for your store batches."
      />

      <Card padding="none">
        {loading ? (
          <div className="space-y-3 p-5">
            <Skeleton className="h-14 w-full" />
            <Skeleton className="h-14 w-full" />
          </div>
        ) : records.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={<ClipboardCheck className="h-6 w-6" />}
              title="No Store Inspections Found"
              description="Request an inspection from any product detail page to evaluate its packaging compliance."
            />
          </div>
        ) : (
          <div className="divide-y divide-sand">
            {records.map((ins) => {
              const violations = ins.checks.filter((c) => c.status !== 'passed');
              return (
                <div
                  key={ins.id}
                  className="flex flex-wrap items-center justify-between gap-4 px-5 py-4 hover:bg-vanilla/30"
                >
                  <div className="flex items-center gap-3.5 min-w-0">
                    <img
                      src={ins.front_image_url}
                      alt={ins.product_name}
                      className="h-12 w-12 shrink-0 rounded border border-sand bg-ivory object-contain"
                    />
                    <div className="min-w-0">
                      <p className="font-semibold text-mahogany">{ins.product_name}</p>
                      <p className="text-xs text-charcoal/70">
                        <span className="font-mono font-semibold text-terracotta">
                          {ins.id}
                        </span>{' '}
                        • Officer {ins.officer_name} •{' '}
                        {formatDisplayDate(ins.inspected_at)}
                      </p>
                      {violations.length > 0 && (
                        <p className="mt-1 text-xs text-status-violation">
                          {violations.length} finding(s): {violations[0].title}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-2.5">
                    <StatusBadge status={ins.status} />
                    <Button
                      size="sm"
                      variant="outline"
                      leftIcon={<Eye className="h-3.5 w-3.5" />}
                      onClick={() => navigate(`/officer/inspections/${ins.id}`)}
                    >
                      View Details
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      leftIcon={<Download className="h-3.5 w-3.5" />}
                      onClick={() => downloadInspectionPdfReport(ins)}
                    >
                      PDF
                    </Button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
};
