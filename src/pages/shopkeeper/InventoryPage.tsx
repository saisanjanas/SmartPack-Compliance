import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowUpDown, Edit2, Eye, Package, Plus, Trash2 } from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton, useToast } from '../../components/common/Feedback';
import { SearchBar, Select } from '../../components/common/FormControls';
import { Modal } from '../../components/common/Modal';
import { StatusBadge } from '../../components/common/StatusBadge';
import {
  ProductFormModal,
  type ProductFormValues,
} from '../../components/product/ProductFormModal';
import { useAppMode } from '../../contexts/AppModeContext';
import { useAuth } from '../../contexts/AuthContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { productImageService } from '../../services/productImageService';
import { productService } from '../../services/productService';
import type { Product } from '../../types';
import { formatDisplayDate } from '../../utils/formatters';

const PAGE_SIZE = 6;

export const InventoryPage: React.FC = () => {
  const { mode } = useAppMode();
  const { user } = useAuth();
  const demoStore = useDemoStore();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [liveProducts, setLiveProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [sortBy, setSortBy] = useState<'expiry' | 'name'>('expiry');
  const [page, setPage] = useState(1);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Product | null>(null);
  const [deleting, setDeleting] = useState<Product | null>(null);

  useEffect(() => {
    if (mode === 'demo') {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    productService
      .listProducts()
      .then((res) => active && setLiveProducts(res))
      .catch(() => active && setLiveProducts([]))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [mode]);

  const source = mode === 'demo' ? demoStore.products : liveProducts;

  const categories = useMemo(() => {
    const set = new Set(source.map((p) => p.category));
    return ['all', ...Array.from(set)];
  }, [source]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = source.filter((p) => {
      if (categoryFilter !== 'all' && p.category !== categoryFilter) return false;
      if (statusFilter !== 'all' && p.compliance_status !== statusFilter) return false;
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        p.brand.toLowerCase().includes(q) ||
        p.batch_number.toLowerCase().includes(q)
      );
    });
    return [...list].sort((a, b) =>
      sortBy === 'expiry'
        ? a.expiry_date.localeCompare(b.expiry_date)
        : a.name.localeCompare(b.name)
    );
  }, [source, search, categoryFilter, statusFilter, sortBy]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const paginated = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  const handleSave = async (values: ProductFormValues) => {
    if (mode === 'demo') {
      if (editing) {
        demoStore.updateProduct(editing.id, values);
        pushToast('Product Updated (Demo)', `${values.name} updated.`, 'success');
      } else {
        demoStore.addProduct({
          ...values,
          shopkeeper_name: user?.store_name || user?.full_name,
        });
        pushToast('Product Added (Demo)', `${values.name} added to inventory.`, 'success');
      }
      setEditing(null);
      return;
    }

    if (editing) {
      let uploadedUrl = values.front_image_url;
      if (values.imageFile) {
        const up = await productImageService.uploadProductImage(
          values.imageFile,
          'front',
          editing.id
        );
        if (up.image_url) uploadedUrl = up.image_url;
      }
      const updated = await productService.updateProduct(editing.id, {
        ...values,
        front_image_url: uploadedUrl,
      });
      setLiveProducts((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
      pushToast('Product Updated', `${updated.name} saved.`, 'success');
    } else {
      const created = await productService.createProduct({
        ...values,
        front_image_url: values.front_image_url,
      });
      if (values.imageFile && created.id) {
        try {
          const up = await productImageService.uploadProductImage(
            values.imageFile,
            'front',
            created.id
          );
          if (up.image_url) created.front_image_url = up.image_url;
        } catch (imgErr: unknown) {
          pushToast(
            'Image Upload Warning',
            (imgErr as { message?: string })?.message ||
              'Product saved, but image upload failed.',
            'warning'
          );
        }
      }
      setLiveProducts((prev) => [created, ...prev]);
      pushToast('Product Created', `${created.name} added.`, 'success');
    }
    setEditing(null);
  };

  const confirmDelete = async () => {
    if (!deleting) return;
    if (mode === 'demo') {
      demoStore.deleteProduct(deleting.id);
      pushToast('Product Removed (Demo)', `${deleting.name} deleted.`, 'info');
      setDeleting(null);
      return;
    }
    try {
      await productService.deleteProduct(deleting.id);
      setLiveProducts((prev) => prev.filter((p) => p.id !== deleting.id));
      pushToast('Product Deleted', `${deleting.name} removed.`, 'info');
    } catch (err: unknown) {
      pushToast(
        'Delete Unsupported or Failed',
        (err as { message?: string })?.message || 'Backend rejected deletion.',
        'error'
      );
    } finally {
      setDeleting(null);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Store Catalog"
        title="Product Inventory"
        subtitle="Manage packaged products, batch quantities, and compliance inspection readiness."
        actions={
          <Button
            leftIcon={<Plus className="h-4 w-4" />}
            onClick={() => {
              setEditing(null);
              setFormOpen(true);
            }}
          >
            Add Product
          </Button>
        }
      />

      <Card padding="none">
        <div className="flex flex-col gap-3 border-b border-sand bg-vanilla/45 p-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-1 flex-wrap items-center gap-3">
            <SearchBar
              value={search}
              onChange={(v) => {
                setSearch(v);
                setPage(1);
              }}
              placeholder="Search product, brand, or batch..."
              className="w-full sm:w-72"
            />
            <div className="w-full sm:w-48">
              <Select
                aria-label="Filter by category"
                value={categoryFilter}
                onChange={(e) => {
                  setCategoryFilter(e.target.value);
                  setPage(1);
                }}
                options={categories.map((c) => ({
                  value: c,
                  label: c === 'all' ? 'All Categories' : c,
                }))}
              />
            </div>
            <div className="w-full sm:w-44">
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
            onClick={() => setSortBy((s) => (s === 'expiry' ? 'name' : 'expiry'))}
          >
            Sort: {sortBy === 'expiry' ? 'Expiry Date' : 'Product Name'}
          </Button>
        </div>

        {loading ? (
          <div className="space-y-3 p-5">
            <Skeleton className="h-14 w-full" />
            <Skeleton className="h-14 w-full" />
          </div>
        ) : paginated.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={<Package className="h-6 w-6" />}
              title="No Products Found"
              description="Adjust your filters or add a new packaged food product."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-sand bg-vanilla/70 text-[11px] font-semibold uppercase tracking-wider text-mahogany">
                <tr>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Batch &amp; Qty</th>
                  <th className="px-4 py-3">Mfg / Expiry</th>
                  <th className="px-4 py-3">Compliance</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand">
                {paginated.map((item) => (
                  <tr key={item.id} className="hover:bg-vanilla/30">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        <img
                          src={item.front_image_url}
                          alt={item.name}
                          className="h-11 w-11 shrink-0 rounded border border-sand bg-ivory object-contain"
                        />
                        <div>
                          <p className="font-semibold text-mahogany">{item.name}</p>
                          <p className="text-xs text-charcoal/70">{item.brand}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/80">
                      {item.category}
                    </td>
                    <td className="px-4 py-3 text-xs">
                      <p className="font-mono font-semibold text-terracotta">
                        {item.batch_number}
                      </p>
                      <p className="text-charcoal/70">
                        {item.quantity} {item.unit || 'units'}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-xs text-charcoal/80">
                      <p>Mfg: {formatDisplayDate(item.manufacturing_date)}</p>
                      <p className="font-medium text-mahogany">
                        Exp: {formatDisplayDate(item.expiry_date)}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={item.compliance_status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Button
                          size="sm"
                          variant="outline"
                          leftIcon={<Eye className="h-3.5 w-3.5" />}
                          onClick={() => navigate(`/shopkeeper/products/${item.id}`)}
                        >
                          Details
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          aria-label={`Edit ${item.name}`}
                          onClick={() => {
                            setEditing(item);
                            setFormOpen(true);
                          }}
                        >
                          <Edit2 className="h-3.5 w-3.5 text-mahogany" />
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          aria-label={`Delete ${item.name}`}
                          onClick={() => setDeleting(item)}
                        >
                          <Trash2 className="h-3.5 w-3.5 text-status-violation" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="flex items-center justify-between border-t border-sand px-4 py-3 text-xs text-charcoal/75">
          <span>
            Showing {paginated.length} of {filtered.length} products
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

      <ProductFormModal
        open={formOpen}
        onClose={() => {
          setFormOpen(false);
          setEditing(null);
        }}
        initialProduct={editing}
        onSubmit={handleSave}
      />

      <Modal
        open={Boolean(deleting)}
        onClose={() => setDeleting(null)}
        title="Remove Product from Inventory?"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleting(null)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={confirmDelete}>
              Confirm Delete
            </Button>
          </>
        }
      >
        <p className="text-sm text-charcoal/85">
          Are you sure you want to remove <strong>{deleting?.name}</strong> (Batch{' '}
          {deleting?.batch_number})?
        </p>
      </Modal>
    </div>
  );
};
