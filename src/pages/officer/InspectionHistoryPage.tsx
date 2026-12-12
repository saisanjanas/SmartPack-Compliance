import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowUpDown, Download, Eye, FileSearch, PlusCircle } from 'lucide-react';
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

const PAGE_SIZE = 6;

export const InspectionHistoryPage: React.FC = () => {
  const { mode } = useAppMode();
  const { inspections: demoInspections } = useDemoStore();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [liveData, setLiveData] = useState<InspectionRecord[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState(
    searchParams.get('status') || 'all'
  );
  const [sortAsc, setSortAsc] = useState(false);
  const [page, setPage] = useState(1);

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
    const list = source.filter((item) => {
      if (statusFilter !== 'all' && item.status !== statusFilter) return false;
      if (!q) return true;
      return (
        item.id.toLowerCase().includes(q) ||
        item.product_name.toLowerCase().includes(q) ||
        item.officer_name.toLowerCase().includes(q)
      );
    });
    return [...list].sort((a, b) => {
      const cmp = a.inspected_at.localeCompare(b.inspected_at);
      return sortAsc ? cmp : -cmp;
    });
  }, [source, search, statusFilter, sortAsc]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const paginated = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Inspection Archive"
        title="Inspection History"
        subtitle="Search, filter, and download formal compliance reports for inspected packaged products."
        actions={
          <Button
            leftIcon={<PlusCircle className="h-4 w-4" />}
            onClick={() => navigate('/officer/new-inspection')}
          >
            New Inspection
          </Button>
        }
      />

      <Card padding="none">
        <div className="flex flex-col gap-3 border-b border-sand bg-vanilla/45 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-1 flex-wrap items-center gap-3">
            <SearchBar
              value={search}
              onChange={(v) => {
                setSearch(v);
                setPage(1);
              }}
              placeholder="Search by Inspection ID, product, or officer..."
              className="w-full sm:w-80"
            />
            <div className="w-full sm:w-48">
              <Select
                aria-label="Filter by compliance status"
                value={statusFilter}
                onChange={(e) => {
                  setStatusFilter(e.target.value);
                  setPage(1);
                }}
                options={[
                  { value: 'all', label: 'All Statuses' },
                  { value: 'compliant', label: 'Compliant' },
                  { value: 'non_compliant', label: 'Non-Compliant' },
                  { value: 'review_required', label: 'Review Required' },
                  { value: 'pending', label: 'Pending' },
                ]}
              />
            </div>
          </div>
          <Button
            size="sm"
            variant="secondary"
            leftIcon={<ArrowUpDown className="h-3.5 w-3.5" />}
            onClick={() => setSortAsc((s) => !s)}
          >
            Date: {sortAsc ? 'Oldest First' : 'Newest First'}
          </Button>
        </div>

        {loading ? (
          <div className="space-y-3 p-5">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : paginated.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={<FileSearch className="h-6 w-6" />}
              title="No Matching Inspections"
              description="Try adjusting your search query or status filter."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-sand bg-vanilla/70 text-[11px] font-semibold uppercase tracking-wider text-mahogany">
                <tr>
                  <th className="px-4 py-3">Inspection ID</th>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Officer</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand">
                {paginated.map((row) => (
                  <tr key={row.id} className="hover:bg-vanilla/30">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-terracotta">
                      {row.id}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        <img
                          src={row.front_image_url}
                          alt={row.product_name}
                          className="h-10 w-10 shrink-0 rounded border border-sand bg-ivory object-contain"
                        />
                        <div>
                          <p className="font-semibold text-mahogany">
                            {row.product_name}
                          </p>
                          <p className="text-xs text-charcoal/65">{row.brand || '—'}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/80">
                      {formatDisplayDate(row.inspected_at)}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={row.status} />
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/85">
                      {row.officer_name}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        <Button
                          size="sm"
                          variant="outline"
                          leftIcon={<Eye className="h-3.5 w-3.5" />}
                          onClick={() => navigate(`/officer/inspections/${row.id}`)}
                        >
                          View
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          aria-label={`Download PDF report for ${row.id}`}
                          onClick={() => downloadInspectionPdfReport(row)}
                        >
                          <Download className="h-4 w-4 text-terracotta" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        <div className="flex items-center justify-between border-t border-sand px-4 py-3 text-xs text-charcoal/75">
          <span>
            Showing {paginated.length} of {filtered.length} inspection records
          </span>
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="secondary"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </Button>
            <span className="font-medium text-mahogany">
              Page {page} of {totalPages}
            </span>
            <Button
              size="sm"
              variant="secondary"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
};
