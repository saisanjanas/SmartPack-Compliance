import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Download, Eye, FileSearch } from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton } from '../../components/common/Feedback';
import { SearchBar, Select } from '../../components/common/FormControls';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useAppMode } from '../../contexts/AppModeContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { inspectionService } from '../../services/inspectionService';
import type { InspectionRecord } from '../../types';
import { formatDisplayDate } from '../../utils/formatters';
import { downloadInspectionPdfReport } from '../../utils/pdfReport';

export const AdminInspectionsPage: React.FC = () => {
  const { mode } = useAppMode();
  const { inspections: demoInspections } = useDemoStore();
  const navigate = useNavigate();

  const [liveData, setLiveData] = useState<InspectionRecord[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('all');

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

  const source = mode === 'demo' ? demoInspections : liveData;

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return source.filter((item) => {
      if (status !== 'all' && item.status !== status) return false;
      if (!q) return true;
      return (
        item.id.toLowerCase().includes(q) ||
        item.product_name.toLowerCase().includes(q) ||
        item.officer_name.toLowerCase().includes(q) ||
        (item.shopkeeper_name || '').toLowerCase().includes(q)
      );
    });
  }, [source, search, status]);

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Platform Oversight"
        title="Platform-Wide Inspection Overview"
        subtitle="Audit compliance assessments across all Customs Officers and registered Shopkeepers."
      />

      <Card padding="none">
        <div className="flex flex-wrap items-center gap-3 border-b border-sand bg-vanilla/45 p-4">
          <SearchBar
            value={search}
            onChange={setSearch}
            placeholder="Search ID, product, officer, or shopkeeper..."
            className="w-full sm:w-80"
          />
          <div className="w-full sm:w-48">
            <Select
              aria-label="Filter status"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              options={[
                { value: 'all', label: 'All Statuses' },
                { value: 'compliant', label: 'Compliant' },
                { value: 'non_compliant', label: 'Non-Compliant' },
                { value: 'review_required', label: 'Review Required' },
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
              icon={<FileSearch className="h-6 w-6" />}
              title="No Inspections Found"
              description="Adjust your search or status filter."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-sand bg-vanilla/70 text-[11px] font-semibold uppercase tracking-wider text-mahogany">
                <tr>
                  <th className="px-4 py-3">Inspection ID</th>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3">Shopkeeper</th>
                  <th className="px-4 py-3">Officer</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Violations</th>
                  <th className="px-4 py-3 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand">
                {filtered.map((item) => {
                  const violationsCount = item.checks.filter(
                    (c) => c.status === 'failed' || c.status === 'missing'
                  ).length;
                  return (
                    <tr key={item.id} className="hover:bg-vanilla/30">
                      <td className="px-4 py-3 font-mono text-xs font-semibold text-terracotta">
                        {item.id}
                      </td>
                      <td className="px-4 py-3 font-medium text-mahogany">
                        {item.product_name}
                      </td>
                      <td className="px-4 py-3 text-xs text-charcoal/80">
                        {item.shopkeeper_name || '—'}
                      </td>
                      <td className="px-4 py-3 text-xs text-charcoal/80">
                        {item.officer_name}
                      </td>
                      <td className="px-4 py-3 text-xs text-charcoal/75">
                        {formatDisplayDate(item.inspected_at)}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge status={item.status} />
                      </td>
                      <td className="px-4 py-3 text-xs font-semibold text-mahogany tabular-nums">
                        {violationsCount}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <Button
                            size="sm"
                            variant="outline"
                            leftIcon={<Eye className="h-3.5 w-3.5" />}
                            onClick={() => navigate(`/officer/inspections/${item.id}`)}
                          >
                            View
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            aria-label={`Download PDF ${item.id}`}
                            onClick={() => downloadInspectionPdfReport(item)}
                          >
                            <Download className="h-4 w-4 text-terracotta" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
