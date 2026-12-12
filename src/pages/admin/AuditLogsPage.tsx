import React, { useEffect, useMemo, useState } from 'react';
import { Info, ScrollText } from 'lucide-react';
import { Card } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton } from '../../components/common/Feedback';
import { SearchBar } from '../../components/common/FormControls';
import { useAppMode } from '../../contexts/AppModeContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { adminService } from '../../services/adminService';
import type { AuditLogEntry } from '../../types';
import { formatDateTime, formatRoleLabel } from '../../utils/formatters';

export const AuditLogsPage: React.FC = () => {
  const { mode } = useAppMode();
  const { auditLogs: demoLogs } = useDemoStore();

  const [liveLogs, setLiveLogs] = useState<AuditLogEntry[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [unavailableNotice, setUnavailableNotice] = useState<string | null>(null);
  const [search, setSearch] = useState('');

  useEffect(() => {
    if (mode === 'demo') {
      setLoading(false);
      setUnavailableNotice(null);
      return;
    }
    let active = true;
    setLoading(true);
    adminService
      .listAuditLogs()
      .then((res) => {
        if (active) {
          setLiveLogs(res);
          setUnavailableNotice(null);
        }
      })
      .catch((err: { message?: string }) => {
        if (active) {
          setLiveLogs([]);
          setUnavailableNotice(
            err.message ||
              'Live audit log endpoint (/api/v1/admin/audit-logs) is not yet available on the connected backend.'
          );
        }
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [mode]);

  const source = mode === 'demo' ? demoLogs : liveLogs;

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return source;
    return source.filter(
      (l) =>
        l.activity.toLowerCase().includes(q) ||
        l.user_name.toLowerCase().includes(q) ||
        l.related_entity.toLowerCase().includes(q) ||
        l.action_details.toLowerCase().includes(q)
    );
  }, [source, search]);

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Traceability & Governance"
        title="Audit Logs"
        subtitle="Chronological log of inspections, inventory updates, and regulatory rule modifications."
      />

      {mode === 'demo' && (
        <div className="flex items-start gap-2.5 rounded-md border border-status-warningBorder bg-status-warningBg px-4 py-3 text-xs text-mahogany">
          <Info className="h-4 w-4 shrink-0 text-burntOrange mt-0.5" />
          <span>
            <strong>Demonstration Audit Trail:</strong> These entries reflect local Demo
            Mode actions. In Live Mode, this page reads from{' '}
            <code>/api/v1/admin/audit-logs</code>.
          </span>
        </div>
      )}

      {unavailableNotice && (
        <div className="flex items-start gap-2.5 rounded-md border border-status-warningBorder bg-status-warningBg px-4 py-3 text-xs text-status-warning">
          <Info className="h-4 w-4 shrink-0 mt-0.5" />
          <span>{unavailableNotice}</span>
        </div>
      )}

      <Card padding="none">
        <div className="border-b border-sand bg-vanilla/45 p-4">
          <SearchBar
            value={search}
            onChange={setSearch}
            placeholder="Filter audit trail by activity, user, or entity..."
            className="w-full sm:w-96"
          />
        </div>

        {loading ? (
          <div className="space-y-3 p-5">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={<ScrollText className="h-6 w-6" />}
              title="No Audit Records Available"
              description={
                unavailableNotice || 'No matching audit entries were found.'
              }
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-sand bg-vanilla/70 text-[11px] font-semibold uppercase tracking-wider text-mahogany">
                <tr>
                  <th className="px-4 py-3">Activity</th>
                  <th className="px-4 py-3">User &amp; Role</th>
                  <th className="px-4 py-3">Related Entity</th>
                  <th className="px-4 py-3">Action Details</th>
                  <th className="px-4 py-3">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand">
                {filtered.map((entry) => (
                  <tr key={entry.id} className="hover:bg-vanilla/30">
                    <td className="px-4 py-3 font-semibold text-mahogany">
                      {entry.activity}
                    </td>
                    <td className="px-4 py-3 text-xs">
                      <p className="font-medium text-charcoal">{entry.user_name}</p>
                      <p className="text-charcoal/65">{formatRoleLabel(entry.user_role)}</p>
                    </td>
                    <td className="px-4 py-3 text-xs">
                      <span className="rounded bg-vanilla px-2 py-0.5 font-mono text-[11px] font-semibold text-terracotta">
                        {entry.related_entity} #{entry.entity_id}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/85 max-w-md">
                      {entry.action_details}
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/70 whitespace-nowrap">
                      {formatDateTime(entry.timestamp)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
