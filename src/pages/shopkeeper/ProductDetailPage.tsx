import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Calendar,
  ClipboardCheck,
  Edit2,
  Eye,
  Factory,
  Package,
} from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton, useToast } from '../../components/common/Feedback';
import { StatusBadge } from '../../components/common/StatusBadge';
import {
  ProductFormModal,
  type ProductFormValues,
} from '../../components/product/ProductFormModal';
import { Package3DViewer } from '../../components/visualisations/Package3DViewer';
import { useAppMode } from '../../contexts/AppModeContext';
import { useAuth } from '../../contexts/AuthContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { inspectionService } from '../../services/inspectionService';
import { productService } from '../../services/productService';
import type { DeclarationFieldKey, InspectionRecord, Product } from '../../types';
import { formatDisplayDate, getDaysRemaining } from '../../utils/formatters';

export const ProductDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { mode } = useAppMode();
  const { user } = useAuth();
  const demoStore = useDemoStore();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const [product, setProduct] = useState<Product | null>(null);
  const [relatedInspections, setRelatedInspections] = useState<InspectionRecord[]>([]);
  const [loading, setLoading] = useState(mode === 'live');
  const [editOpen, setEditOpen] = useState(false);
  const [requesting, setRequesting] = useState(false);
  const [selectedField, setSelectedField] = useState<DeclarationFieldKey | null>(
    'net_quantity'
  );

  useEffect(() => {
    if (!id) return;
    if (mode === 'demo') {
      const found = demoStore.products.find((p) => p.id === id) || null;
      setProduct(found);
      setRelatedInspections(
        demoStore.inspections.filter((i) => i.product_id === id)
      );
      setLoading(false);
      return;
    }

    let active = true;
    setLoading(true);
    Promise.all([
      productService.getProductById(id),
      inspectionService.listInspections().catch(() => []),
    ])
      .then(([prod, insps]) => {
        if (!active) return;
        setProduct(prod);
        setRelatedInspections(insps.filter((i) => i.product_id === id));
      })
      .catch(() => active && setProduct(null))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [id, mode, demoStore.products, demoStore.inspections]);

  if (loading) {
    return <Skeleton className="h-96 w-full" />;
  }

  if (!product) {
    return (
      <EmptyState
        icon={<Package className="h-6 w-6" />}
        title="Product Not Found"
        description="The requested inventory item does not exist."
        action={
          <Button variant="secondary" onClick={() => navigate('/shopkeeper/inventory')}>
            Return to Inventory
          </Button>
        }
      />
    );
  }

  const latestInspection = relatedInspections[0];
  const daysLeft = getDaysRemaining(product.expiry_date);

  const handleRequestInspection = async () => {
    setRequesting(true);
    try {
      if (mode === 'demo') {
        demoStore.requestInspectionForProduct(
          product.id,
          user?.full_name || 'Shopkeeper'
        );
        pushToast(
          'Inspection Requested (Demo)',
          `${product.name} queued for Customs verification.`,
          'success'
        );
      } else {
        await inspectionService.requestShopkeeperInspection(product.id);
        pushToast(
          'Inspection Requested',
          `Verification ticket submitted for ${product.name}.`,
          'success'
        );
      }
    } catch (err: unknown) {
      pushToast(
        'Request Failed',
        (err as { message?: string })?.message || 'Unable to submit inspection request.',
        'error'
      );
    } finally {
      setRequesting(false);
    }
  };

  const handleEditSubmit = async (values: ProductFormValues) => {
    if (mode === 'demo') {
      demoStore.updateProduct(product.id, values);
      pushToast('Product Updated (Demo)', `${values.name} saved.`, 'success');
      return;
    }
    const updated = await productService.updateProduct(product.id, values);
    setProduct(updated);
    pushToast('Product Updated', `${updated.name} updated.`, 'success');
  };

  return (
    <div className="space-y-6">
      <PageHeader
        kicker={`Inventory SKU ${product.id}`}
        title={product.name}
        subtitle={`${product.brand} • ${product.category} • Batch ${product.batch_number}`}
        actions={
          <>
            <Button
              variant="secondary"
              leftIcon={<ArrowLeft className="h-4 w-4" />}
              onClick={() => navigate('/shopkeeper/inventory')}
            >
              Inventory
            </Button>
            <Button
              variant="outline"
              leftIcon={<Edit2 className="h-4 w-4" />}
              onClick={() => setEditOpen(true)}
            >
              Edit Product
            </Button>
            <Button
              variant="primary"
              loading={requesting}
              leftIcon={<ClipboardCheck className="h-4 w-4" />}
              onClick={handleRequestInspection}
            >
              Request Inspection
            </Button>
          </>
        }
      />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="xl:col-span-6">
          <Package3DViewer
            modelType={product.model_type}
            productName={product.name}
            brand={product.brand}
            frontImageUrl={product.front_image_url}
            backImageUrl={product.back_image_url}
            extracted={
              latestInspection?.extracted_data || {
                product_name: product.name,
                brand: product.brand,
                manufacturer: product.manufacturer,
                net_quantity: product.net_quantity_declared,
                mrp: product.mrp,
                batch_number: product.batch_number,
                manufacturing_date: product.manufacturing_date,
                expiry_date: product.expiry_date,
                fssai_license: product.fssai_license,
              }
            }
            declarationZones={latestInspection?.declaration_zones}
            selectedField={selectedField}
            onSelectField={setSelectedField}
          />
        </div>

        <div className="xl:col-span-6 space-y-5">
          <Card>
            <div className="flex items-center justify-between border-b border-sand pb-3">
              <h2 className="font-serif text-lg font-bold text-mahogany">
                Product &amp; Batch Identification
              </h2>
              <StatusBadge status={product.compliance_status} />
            </div>

            <dl className="mt-4 grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
              <div className="rounded border border-sand bg-ivory/60 p-3">
                <dt className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-mahogany/70">
                  <Factory className="h-3.5 w-3.5 text-burntOrange" />
                  <span>Manufacturer</span>
                </dt>
                <dd className="mt-1 font-semibold text-mahogany">
                  {product.manufacturer}
                </dd>
                {product.manufacturer_address && (
                  <dd className="mt-0.5 text-charcoal/70">
                    {product.manufacturer_address}
                  </dd>
                )}
              </div>

              <div className="rounded border border-sand bg-ivory/60 p-3">
                <dt className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wider text-mahogany/70">
                  <Calendar className="h-3.5 w-3.5 text-burntOrange" />
                  <span>Shelf-Life Window</span>
                </dt>
                <dd className="mt-1 text-charcoal">
                  Mfg: <strong>{formatDisplayDate(product.manufacturing_date)}</strong>
                </dd>
                <dd className="mt-0.5 text-charcoal">
                  Exp: <strong>{formatDisplayDate(product.expiry_date)}</strong> (
                  <span
                    className={
                      daysLeft < 0
                        ? 'text-status-violation font-semibold'
                        : daysLeft <= 7
                        ? 'text-status-warning font-semibold'
                        : 'text-status-compliant font-semibold'
                    }
                  >
                    {daysLeft < 0
                      ? `Expired ${Math.abs(daysLeft)}d ago`
                      : `${daysLeft}d left`}
                  </span>
                  )
                </dd>
              </div>

              <div className="rounded border border-sand bg-ivory/60 p-3">
                <dt className="text-[10px] font-semibold uppercase tracking-wider text-mahogany/70">
                  Stock &amp; Declared Price
                </dt>
                <dd className="mt-1 font-semibold text-mahogany">
                  {product.quantity} {product.unit || 'units'} •{' '}
                  {product.net_quantity_declared || '—'}
                </dd>
                <dd className="mt-0.5 text-charcoal/75">
                  MRP: {product.mrp || '—'}
                </dd>
              </div>

              <div className="rounded border border-sand bg-ivory/60 p-3">
                <dt className="text-[10px] font-semibold uppercase tracking-wider text-mahogany/70">
                  FSSAI Licence
                </dt>
                <dd className="mt-1 font-mono font-semibold text-terracotta">
                  {product.fssai_license || 'Not entered'}
                </dd>
                <dd className="mt-0.5 text-charcoal/75">Batch {product.batch_number}</dd>
              </div>
            </dl>
          </Card>

          <Card>
            <h2 className="font-serif text-lg font-bold text-mahogany">
              Inspection History for This Product
            </h2>
            {relatedInspections.length === 0 ? (
              <p className="mt-3 text-xs text-charcoal/70">
                No completed inspections linked yet. Use &ldquo;Request Inspection&rdquo;
                above to queue this batch.
              </p>
            ) : (
              <div className="mt-3 space-y-2.5">
                {relatedInspections.map((ins) => (
                  <div
                    key={ins.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded border border-sand bg-ivory/70 p-3"
                  >
                    <div>
                      <p className="text-xs font-semibold text-mahogany">
                        {ins.id} • {ins.officer_name}
                      </p>
                      <p className="text-[11px] text-charcoal/70">
                        {formatDisplayDate(ins.inspected_at)}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={ins.status} />
                      <Button
                        size="sm"
                        variant="outline"
                        leftIcon={<Eye className="h-3.5 w-3.5" />}
                        onClick={() => navigate(`/officer/inspections/${ins.id}`)}
                      >
                        Report
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>

      <ProductFormModal
        open={editOpen}
        onClose={() => setEditOpen(false)}
        initialProduct={product}
        onSubmit={handleEditSubmit}
      />
    </div>
  );
};
