import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  FileText,
  Sparkles,
} from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { EmptyState, PageHeader, Skeleton } from '../../components/common/Feedback';
import { StatusBadge } from '../../components/common/StatusBadge';
import { Package3DViewer } from '../../components/visualisations/Package3DViewer';
import { useAppMode } from '../../contexts/AppModeContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { inspectionService } from '../../services/inspectionService';
import type { DeclarationFieldKey, InspectionRecord } from '../../types';
import { formatDateTime } from '../../utils/formatters';
import { downloadInspectionPdfReport } from '../../utils/pdfReport';

export const InspectionResultPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { mode } = useAppMode();
  const { inspections: demoInspections } = useDemoStore();
  const navigate = useNavigate();

  const [inspection, setInspection] = useState<InspectionRecord | null>(null);
  const [loading, setLoading] = useState(mode === 'live');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [selectedField, setSelectedField] = useState<DeclarationFieldKey | null>(
    'net_quantity'
  );
  const [expandedChecks, setExpandedChecks] = useState<Record<string, boolean>>({});

  useEffect(() => {
    if (!id) return;
    if (mode === 'demo') {
      const found = demoInspections.find((i) => i.id === id) || null;
      setInspection(found);
      setLoading(false);
      setErrorMsg(found ? null : `Inspection ${id} was not found in Demo records.`);
      return;
    }

    let active = true;
    setLoading(true);
    inspectionService
      .getInspectionById(id)
      .then((res) => {
        if (active) {
          setInspection(res);
          setErrorMsg(null);
        }
      })
      .catch((err: { message?: string }) => {
        if (active) setErrorMsg(err.message || 'Unable to load inspection record.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [id, mode, demoInspections]);

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-12 w-1/2" />
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Skeleton className="h-96 w-full" />
          <Skeleton className="h-96 w-full" />
        </div>
      </div>
    );
  }

  if (errorMsg || !inspection) {
    return (
      <EmptyState
        icon={<FileText className="h-6 w-6" />}
        title="Inspection Record Unavailable"
        description={errorMsg || 'The requested inspection record could not be located.'}
        action={
          <Button variant="secondary" onClick={() => navigate(-1)}>
            Go Back
          </Button>
        }
      />
    );
  }

  const passedChecks = inspection.checks.filter((c) => c.status === 'passed');
  const issueChecks = inspection.checks.filter((c) => c.status !== 'passed');

  const toggleExpand = (checkId: string) => {
    setExpandedChecks((prev) => ({ ...prev, [checkId]: !prev[checkId] }));
  };

  return (
    <div className="space-y-6">
      <PageHeader
        kicker={`Inspection ${inspection.id}`}
        title={inspection.product_name}
        subtitle={`Inspected by ${inspection.officer_name} on ${formatDateTime(
          inspection.inspected_at
        )}`}
        actions={
          <>
            <Button
              variant="secondary"
              leftIcon={<ArrowLeft className="h-4 w-4" />}
              onClick={() => navigate(-1)}
            >
              Back
            </Button>
            <Button
              variant="primary"
              leftIcon={<Download className="h-4 w-4" />}
              onClick={() => downloadInspectionPdfReport(inspection)}
            >
              Download PDF Report
            </Button>
          </>
        }
      />

      {/* Top Metadata Strip */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-6">
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-mahogany/70">
                Overall Status
              </p>
              <div className="mt-1">
                <StatusBadge status={inspection.status} />
              </div>
            </div>
            {inspection.compliance_score != null && (
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wider text-mahogany/70">
                  Compliance Score
                </p>
                <p className="mt-0.5 text-xl font-bold text-mahogany tabular-nums">
                  {inspection.compliance_score}%
                </p>
              </div>
            )}
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-mahogany/70">
                Brand &amp; Batch
              </p>
              <p className="mt-0.5 text-sm font-medium text-charcoal">
                {inspection.brand || '—'} • {inspection.batch_number || '—'}
              </p>
            </div>
          </div>

          <span className="rounded border border-sand bg-vanilla px-3 py-1 text-xs font-semibold text-mahogany">
            {inspection.source === 'demo_simulation'
              ? 'DEMO SIMULATION RECORD'
              : 'LIVE API RECORD'}
          </span>
        </div>

        {inspection.ai_summary && (
          <div className="mt-4 flex items-start gap-2.5 rounded border border-sand bg-ivory/80 p-3.5 text-xs leading-relaxed text-charcoal">
            <Sparkles className="h-4 w-4 shrink-0 text-burntOrange mt-0.5" />
            <div>
              <span className="font-semibold text-mahogany">
                Compliance Intelligence Summary:{' '}
              </span>
              {inspection.ai_summary}
            </div>
          </div>
        )}

        {inspection.ocr_warnings && inspection.ocr_warnings.length > 0 && (
          <div className="mt-3 rounded border border-status-warningBorder bg-status-warningBg px-3.5 py-2.5 text-xs text-status-warning space-y-1">
            {inspection.ocr_warnings.map((w, idx) => (
              <p key={idx}>• {w}</p>
            ))}
          </div>
        )}
      </Card>

      {/* 3D Package Lab + Extracted Declaration Selector */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="xl:col-span-6">
          <Package3DViewer
            modelType={inspection.model_type}
            productName={inspection.product_name}
            brand={inspection.brand || 'SmartPack'}
            frontImageUrl={inspection.front_image_url}
            backImageUrl={inspection.back_image_url}
            extracted={inspection.extracted_data}
            declarationZones={inspection.declaration_zones}
            selectedField={selectedField}
            onSelectField={(field) => setSelectedField(field)}
          />
        </div>

        <div className="xl:col-span-6 space-y-5">
          <Card>
            <h2 className="font-serif text-lg font-bold text-mahogany">
              Extracted Declarations
            </h2>
            <p className="mt-0.5 text-xs text-charcoal/70">
              Click any mapped declaration below to highlight its location on the 3D package.
            </p>

            <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              {(
                [
                  ['product_name', 'Product Name', inspection.extracted_data.product_name],
                  ['brand', 'Brand', inspection.extracted_data.brand],
                  ['net_quantity', 'Net Quantity', inspection.extracted_data.net_quantity],
                  ['mrp', 'MRP Declaration', inspection.extracted_data.mrp],
                  ['manufacturer', 'Manufacturer', inspection.extracted_data.manufacturer],
                  [
                    'manufacturer_address',
                    'Address',
                    inspection.extracted_data.manufacturer_address,
                  ],
                  ['batch_number', 'Batch Number', inspection.extracted_data.batch_number],
                  [
                    'manufacturing_date',
                    'Mfg Date',
                    inspection.extracted_data.manufacturing_date,
                  ],
                  ['expiry_date', 'Expiry / Best Before', inspection.extracted_data.expiry_date],
                  ['fssai_license', 'FSSAI Licence', inspection.extracted_data.fssai_license],
                  ['veg_non_veg', 'Veg / Non-Veg', inspection.extracted_data.veg_non_veg],
                  ['ingredients', 'Ingredients', inspection.extracted_data.ingredients],
                ] as Array<[DeclarationFieldKey, string, string | null | undefined]>
              ).map(([fieldKey, label, val]) => {
                const isMapped = inspection.declaration_zones?.some(
                  (z) => z.field === fieldKey
                );
                const isSelected = selectedField === fieldKey;

                return (
                  <button
                    key={fieldKey}
                    type="button"
                    onClick={() => isMapped && setSelectedField(fieldKey)}
                    className={`rounded border p-2.5 text-left transition-colors ${
                      isSelected
                        ? 'border-burntOrange bg-vanilla shadow-sm'
                        : isMapped
                        ? 'border-sand bg-ivory/70 hover:border-burntOrange/70'
                        : 'border-sand/70 bg-ivory/40 cursor-default'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-semibold uppercase tracking-wider text-mahogany/75">
                        {label}
                      </span>
                      {isMapped && (
                        <span className="text-[10px] font-semibold text-burntOrange">
                          3D Pin
                        </span>
                      )}
                    </div>
                    <p
                      className={`mt-1 text-xs font-medium line-clamp-2 ${
                        val ? 'text-charcoal' : 'text-status-violation italic'
                      }`}
                    >
                      {val || 'Not extracted / Missing'}
                    </p>
                  </button>
                );
              })}
            </div>
          </Card>
        </div>
      </div>

      {/* Expandable Violations & Passed Checks */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-status-violation" />
              <h2 className="font-serif text-lg font-bold text-mahogany">
                Violations &amp; Warnings ({issueChecks.length})
              </h2>
            </div>
          </div>

          {issueChecks.length === 0 ? (
            <p className="rounded border border-status-compliantBorder bg-status-compliantBg p-4 text-xs font-medium text-status-compliant">
              No violations or OCR warnings flagged in this inspection.
            </p>
          ) : (
            <div className="space-y-3">
              {issueChecks.map((chk) => {
                const open = Boolean(expandedChecks[chk.id]);
                return (
                  <div
                    key={chk.id}
                    className="rounded border border-sand bg-ivory/70 overflow-hidden"
                  >
                    <button
                      type="button"
                      onClick={() => toggleExpand(chk.id)}
                      className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-vanilla/60"
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-mahogany">{chk.title}</p>
                        <p className="mt-0.5 truncate text-xs text-charcoal/70">
                          {chk.regulatory_reference || 'Regulatory verification check'}
                        </p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <StatusBadge status={chk.status} />
                        {open ? (
                          <ChevronUp className="h-4 w-4 text-mahogany" />
                        ) : (
                          <ChevronDown className="h-4 w-4 text-mahogany" />
                        )}
                      </div>
                    </button>

                    {open && (
                      <div className="border-t border-sand bg-cream px-4 py-3 text-xs space-y-2">
                        <p>
                          <strong className="text-mahogany">Requirement:</strong>{' '}
                          {chk.expected_requirement}
                        </p>
                        <p>
                          <strong className="text-mahogany">Extracted Value:</strong>{' '}
                          {chk.extracted_value || 'Missing / None detected'}
                        </p>
                        {chk.explanation && (
                          <p>
                            <strong className="text-mahogany">Finding:</strong>{' '}
                            {chk.explanation}
                          </p>
                        )}
                        {chk.regulatory_reference && (
                          <p className="text-terracotta font-medium">
                            Reference: {chk.regulatory_reference}
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </Card>

        <Card>
          <div className="mb-4 flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-status-compliant" />
            <h2 className="font-serif text-lg font-bold text-mahogany">
              Passed Checks ({passedChecks.length})
            </h2>
          </div>

          <div className="space-y-3">
            {passedChecks.map((chk) => {
              const open = Boolean(expandedChecks[chk.id]);
              return (
                <div
                  key={chk.id}
                  className="rounded border border-sand bg-ivory/70 overflow-hidden"
                >
                  <button
                    type="button"
                    onClick={() => toggleExpand(chk.id)}
                    className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-vanilla/60"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-mahogany">{chk.title}</p>
                      <p className="mt-0.5 truncate text-xs text-charcoal/70">
                        {chk.extracted_value || 'Verified'}
                      </p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <StatusBadge status={chk.status} />
                      {open ? (
                        <ChevronUp className="h-4 w-4 text-mahogany" />
                      ) : (
                        <ChevronDown className="h-4 w-4 text-mahogany" />
                      )}
                    </div>
                  </button>
                  {open && (
                    <div className="border-t border-sand bg-cream px-4 py-3 text-xs space-y-1.5">
                      <p>{chk.explanation || chk.expected_requirement}</p>
                      {chk.regulatory_reference && (
                        <p className="text-terracotta font-medium">
                          {chk.regulatory_reference}
                        </p>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </Card>
      </div>

      {inspection.extracted_data.raw_ocr_text && (
        <Card>
          <h2 className="font-serif text-base font-bold text-mahogany">
            Retained Raw OCR Text
          </h2>
          <p className="mt-0.5 text-xs text-charcoal/70">
            Unmodified OCR transcript preserved for manual verification.
          </p>
          <pre className="mt-3 max-h-60 overflow-auto whitespace-pre-wrap rounded border border-sand bg-ivory/75 p-3 font-mono text-xs text-charcoal">
            {inspection.extracted_data.raw_ocr_text}
          </pre>
        </Card>
      )}
    </div>
  );
};
