import React, { useEffect, useMemo, useState } from 'react';
import { BookOpenCheck, Edit2 } from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton, useToast } from '../../components/common/Feedback';
import { Input, SearchBar, Select } from '../../components/common/FormControls';
import { Modal } from '../../components/common/Modal';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useAppMode } from '../../contexts/AppModeContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { complianceService } from '../../services/complianceService';
import type { RegulatoryRule } from '../../types';
import { formatDisplayDate } from '../../utils/formatters';

export const RegulatoryRulesPage: React.FC = () => {
  const { mode } = useAppMode();
  const demoStore = useDemoStore();
  const { pushToast } = useToast();

  const [liveRules, setLiveRules] = useState<RegulatoryRule[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [editing, setEditing] = useState<RegulatoryRule | null>(null);
  const [editDesc, setEditDesc] = useState('');
  const [editStatus, setEditStatus] = useState<'active' | 'draft' | 'archived'>(
    'active'
  );

  useEffect(() => {
    if (mode === 'demo') {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    complianceService
      .listRules()
      .then((res) => active && setLiveRules(res))
      .catch(() => active && setLiveRules([]))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [mode]);

  const source = mode === 'demo' ? demoStore.rules : liveRules;

  const categories = useMemo(
    () => ['all', ...Array.from(new Set(source.map((r) => r.category)))],
    [source]
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return source.filter((r) => {
      if (category !== 'all' && r.category !== category) return false;
      if (!q) return true;
      return (
        r.name.toLowerCase().includes(q) ||
        r.regulatory_reference.toLowerCase().includes(q) ||
        r.rule_code.toLowerCase().includes(q)
      );
    });
  }, [source, search, category]);

  const openEdit = (rule: RegulatoryRule) => {
    setEditing(rule);
    setEditDesc(rule.description);
    setEditStatus(rule.status);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    if (mode === 'demo') {
      demoStore.updateRule(editing.id, {
        description: editDesc,
        status: editStatus,
      });
      pushToast('Rule Updated (Demo)', `${editing.rule_code} updated.`, 'success');
      setEditing(null);
      return;
    }
    try {
      const updated = await complianceService.updateRule(editing.id, {
        description: editDesc,
        status: editStatus,
      });
      setLiveRules((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      pushToast('Regulatory Rule Saved', `${updated.rule_code} updated.`, 'success');
      setEditing(null);
    } catch (err: unknown) {
      pushToast(
        'Update Failed',
        (err as { message?: string })?.message || 'Unable to update regulatory rule.',
        'error'
      );
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Member 3 Regulatory Knowledge Base"
        title="Regulatory Rule Management"
        subtitle={
          mode === 'demo'
            ? 'DEMO MODE: Sample Indian Legal Metrology (2011) and FSSAI Labelling (2020) rule catalog.'
            : 'Synchronised with Member 3 Regulatory Service.'
        }
      />

      <Card padding="none">
        <div className="flex flex-wrap items-center gap-3 border-b border-sand bg-vanilla/45 p-4">
          <SearchBar
            value={search}
            onChange={setSearch}
            placeholder="Search rule name, code, or statutory reference..."
            className="w-full sm:w-80"
          />
          <div className="w-full sm:w-56">
            <Select
              aria-label="Filter by regulatory category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              options={categories.map((c) => ({
                value: c,
                label: c === 'all' ? 'All Categories' : c,
              }))}
            />
          </div>
        </div>

        {loading ? (
          <div className="space-y-3 p-5">
            <Skeleton className="h-14 w-full" />
            <Skeleton className="h-14 w-full" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={<BookOpenCheck className="h-6 w-6" />}
              title="No Rules Found"
              description="Try clearing your search or category filter."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-sand bg-vanilla/70 text-[11px] font-semibold uppercase tracking-wider text-mahogany">
                <tr>
                  <th className="px-4 py-3">Rule &amp; Code</th>
                  <th className="px-4 py-3">Regulatory Reference</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Effective Date</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Edit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand">
                {filtered.map((rule) => (
                  <tr key={rule.id} className="hover:bg-vanilla/30">
                    <td className="px-4 py-3">
                      <p className="font-semibold text-mahogany">{rule.name}</p>
                      <p className="font-mono text-[11px] text-terracotta">
                        {rule.rule_code}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/85 max-w-xs">
                      {rule.regulatory_reference}
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/80">
                      {rule.category}
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/75">
                      {formatDisplayDate(rule.effective_date)}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge
                        status={rule.status === 'active' ? 'active' : 'pending'}
                      />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button
                        size="sm"
                        variant="outline"
                        leftIcon={<Edit2 className="h-3.5 w-3.5" />}
                        onClick={() => openEdit(rule)}
                      >
                        Edit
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
        open={Boolean(editing)}
        onClose={() => setEditing(null)}
        title={`Edit Rule — ${editing?.rule_code || ''}`}
        subtitle={editing?.regulatory_reference}
      >
        {editing && (
          <form onSubmit={handleSave} className="space-y-4">
            <Input
              label="Rule Name"
              value={editing.name}
              disabled
            />
            <div>
              <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-mahogany">
                Rule Guidance / Description
              </label>
              <textarea
                rows={3}
                value={editDesc}
                onChange={(e) => setEditDesc(e.target.value)}
                className="w-full rounded border border-mutedBeige bg-cream p-3 text-sm text-charcoal focus:border-burntOrange focus:outline-none focus:ring-2 focus:ring-burntOrange/20"
              />
            </div>
            <Select
              label="Enforcement Status"
              value={editStatus}
              onChange={(e) =>
                setEditStatus(e.target.value as 'active' | 'draft' | 'archived')
              }
              options={[
                { value: 'active', label: 'Active' },
                { value: 'draft', label: 'Draft' },
                { value: 'archived', label: 'Archived' },
              ]}
            />
            <div className="flex justify-end gap-2 pt-2">
              <Button variant="secondary" onClick={() => setEditing(null)}>
                Cancel
              </Button>
              <Button type="submit">Save Rule Changes</Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
};
