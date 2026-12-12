import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Package,
  Plus,
  XCircle,
} from 'lucide-react';
import {
  CategoryBarChart,
  CompliancePieChart,
} from '../../components/charts/ComplianceCharts';
import { Button } from '../../components/common/Button';
import { Card, StatCard } from '../../components/common/Card';
import { PageHeader, useToast } from '../../components/common/Feedback';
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
import {
  formatDisplayDate,
  getDaysRemaining,
  getExpiryBucket,
} from '../../utils/formatters';

export const ShopkeeperDashboard: React.FC = () => {
  const { mode } = useAppMode();
  const { user } = useAuth();
  const demoStore = useDemoStore();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [liveProducts, setLiveProducts] = useState<Product[]>([]);
  const [addModalOpen, setAddModalOpen] = useState(false);

  useEffect(() => {
    if (mode === 'live') {
      productService
        .listProducts()
        .then(setLiveProducts)
        .catch(() => setLiveProducts([]));
    }
  }, [mode]);

  const products = mode === 'demo' ? demoStore.products : liveProducts;

  const metrics = useMemo(() => {
    const total = products.length;
    const compliant = products.filter((p) => p.compliance_status === 'compliant').length;
    const nonCompliant = products.filter(
      (p) => p.compliance_status === 'non_compliant'
    ).length;
    const pending = products.filter(
      (p) =>
        p.compliance_status === 'pending' ||
        p.compliance_status === 'review_required'
    ).length;

    let expiringSoon = 0;
    let expired = 0;
    products.forEach((p) => {
      const bucket = getExpiryBucket(getDaysRemaining(p.expiry_date));
      if (bucket === 'expired') expired += 1;
      else if (bucket === 'within_7_days' || bucket === 'within_30_days')
        expiringSoon += 1;
    });

    return { total, compliant, nonCompliant, expiringSoon, expired, pending };
  }, [products]);

  const compliancePie = useMemo(
    () => [
      { name: 'Compliant', value: metrics.compliant, color: '#2E6B47' },
      { name: 'Non-Compliant', value: metrics.nonCompliant, color: '#963228' },
      { name: 'Pending / Review', value: metrics.pending, color: '#FFB142' },
    ],
    [metrics]
  );

  const expiryBar = useMemo(() => {
    let expired = 0;
    let d7 = 0;
    let d30 = 0;
    let safe = 0;
    products.forEach((p) => {
      const b = getExpiryBucket(getDaysRemaining(p.expiry_date));
      if (b === 'expired') expired++;
      else if (b === 'within_7_days') d7++;
      else if (b === 'within_30_days') d30++;
      else safe++;
    });
    return [
      { label: 'Expired', count: expired, fill: '#963228' },
      { label: '≤ 7 Days', count: d7, fill: '#C65A27' },
      { label: '≤ 30 Days', count: d30, fill: '#FFB142' },
      { label: 'Safe', count: safe, fill: '#2E6B47' },
    ];
  }, [products]);

  const categoryBar = useMemo(() => {
    const counts: Record<string, number> = {};
    products.forEach((p) => {
      const short = p.category.split('&')[0].trim();
      counts[short] = (counts[short] || 0) + 1;
    });
    return Object.entries(counts).map(([label, count]) => ({ label, count }));
  }, [products]);

  const handleAddProduct = async (values: ProductFormValues) => {
    if (mode === 'demo') {
      const created = demoStore.addProduct({
        ...values,
        shopkeeper_name: user?.store_name || user?.full_name,
      });
      pushToast('Product Added (Demo)', `${created.name} added to inventory.`, 'success');
      return;
    }
    const created = await productService.createProduct({
      ...values,
      front_image_url: values.imageFile ? undefined : values.front_image_url,
    });
    if (values.imageFile && created.id) {
      try {
        const up = await productImageService.uploadProductImage(
          values.imageFile,
          'front',
          created.id
        );
        if (up.image_url) created.front_image_url = up.image_url;
      } catch {
        // Product is saved; image upload warning can be surfaced in inventory
      }
    }
    setLiveProducts((prev) => [created, ...prev]);
    pushToast('Product Added', `${created.name} saved to backend.`, 'success');
  };

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Shopkeeper Portal"
        title="Store Inventory & Shelf-Life Intelligence"
        subtitle="Track packaged goods, monitor expiry thresholds, and keep labels inspection-ready."
        actions={
          <>
            <Button
              variant="secondary"
              leftIcon={<Clock className="h-4 w-4" />}
              onClick={() => navigate('/shopkeeper/expiry')}
            >
              Check Expiry
            </Button>
            <Button
              variant="outline"
              leftIcon={<ClipboardCheck className="h-4 w-4" />}
              onClick={() => navigate('/shopkeeper/inventory')}
            >
              View Inventory
            </Button>
            <Button
              variant="primary"
              leftIcon={<Plus className="h-4 w-4" />}
              onClick={() => setAddModalOpen(true)}
            >
              Add Product
            </Button>
          </>
        }
      />

      {/* 6 KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <StatCard
          label="Total Products"
          value={metrics.total}
          icon={<Package className="h-5 w-5" />}
          onClick={() => navigate('/shopkeeper/inventory')}
        />
        <StatCard
          label="Compliant"
          value={metrics.compliant}
          accent="compliant"
          icon={<CheckCircle2 className="h-5 w-5" />}
        />
        <StatCard
          label="Non-Compliant"
          value={metrics.nonCompliant}
          accent="violation"
          icon={<XCircle className="h-5 w-5" />}
        />
        <StatCard
          label="Expiring Soon"
          value={metrics.expiringSoon}
          accent="warning"
          icon={<AlertTriangle className="h-5 w-5" />}
          onClick={() => navigate('/shopkeeper/expiry')}
        />
        <StatCard
          label="Expired"
          value={metrics.expired}
          accent="violation"
          icon={<Clock className="h-5 w-5" />}
          onClick={() => navigate('/shopkeeper/expiry')}
        />
        <StatCard
          label="Pending Checks"
          value={metrics.pending}
          icon={<ClipboardCheck className="h-5 w-5" />}
          onClick={() => navigate('/shopkeeper/inspections')}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">
            Inventory Distribution
          </h2>
          <p className="mb-3 text-xs text-charcoal/70">SKUs grouped by food category</p>
          <CategoryBarChart data={categoryBar} seriesLabel="Products" />
        </Card>

        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">
            Compliance Overview
          </h2>
          <p className="mb-3 text-xs text-charcoal/70">
            Current labelling compliance status
          </p>
          <CompliancePieChart data={compliancePie} />
        </Card>

        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">Expiry Overview</h2>
          <p className="mb-3 text-xs text-charcoal/70">
            Shelf-life urgency across active batches
          </p>
          <CategoryBarChart data={expiryBar} seriesLabel="Batches" />
        </Card>
      </div>

      {/* Recent Product Activity */}
      <Card padding="none">
        <div className="flex items-center justify-between border-b border-sand px-5 py-4">
          <div>
            <h2 className="font-serif text-lg font-bold text-mahogany">
              Recent Product Activity
            </h2>
            <p className="text-xs text-charcoal/70">
              Select any item to view 3D packaging, batch details, or request inspection.
            </p>
          </div>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => navigate('/shopkeeper/inventory')}
          >
            Open Full Inventory
          </Button>
        </div>

        <div className="divide-y divide-sand">
          {products.slice(0, 5).map((p) => (
            <div
              key={p.id}
              className="flex flex-wrap items-center justify-between gap-4 px-5 py-3.5 hover:bg-vanilla/35"
            >
              <div className="flex items-center gap-3.5">
                <img
                  src={p.front_image_url}
                  alt={p.name}
                  className="h-12 w-12 rounded border border-sand bg-ivory object-contain p-0.5"
                />
                <div>
                  <p className="text-sm font-semibold text-mahogany">{p.name}</p>
                  <p className="text-xs text-charcoal/70">
                    {p.brand} • Batch {p.batch_number} • Exp{' '}
                    {formatDisplayDate(p.expiry_date)}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <StatusBadge status={p.compliance_status} />
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => navigate(`/shopkeeper/products/${p.id}`)}
                >
                  View Product
                </Button>
              </div>
            </div>
          ))}
        </div>
      </Card>

      <ProductFormModal
        open={addModalOpen}
        onClose={() => setAddModalOpen(false)}
        onSubmit={handleAddProduct}
      />
    </div>
  );
};
