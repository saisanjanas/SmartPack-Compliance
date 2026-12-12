import React, { useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileImage,
  FlaskConical,
  ScanLine,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { PageHeader, useToast } from '../../components/common/Feedback';
import { Input, Select } from '../../components/common/FormControls';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useAppMode } from '../../contexts/AppModeContext';
import { useAuth } from '../../contexts/AuthContext';
import { useDemoStore } from '../../contexts/DemoStoreContext';
import { inspectionService } from '../../services/inspectionService';
import type { InspectionRecord, PackageModelType } from '../../types';

const PIPELINE_STEPS = [
  'Image Uploaded',
  'OCR Processing',
  'Information Extracted',
  'Compliance Evaluation',
  'Results Ready',
];

const DEMO_SAMPLE_PRESETS: Array<{
  id: string;
  label: string;
  productName: string;
  brand: string;
  modelType: PackageModelType;
  frontUrl: string;
  backUrl: string;
  simulateViolation?: boolean;
}> = [
  {
    id: 'preset-cocoa',
    label: 'Cocoa Crème Sandwich Cookies (Compliant Sample)',
    productName: 'Cocoa Crème Chocolate Sandwich Cookies',
    brand: 'Artisan Bakery',
    modelType: 'cookie_packet',
    frontUrl: '/product-images/cocoa-creme-front.svg',
    backUrl: '/product-images/cocoa-creme-back.svg',
  },
  {
    id: 'preset-can',
    label: 'Kisan Harvest Whole Peeled Tomatoes Can (Compliant Sample)',
    productName: 'Organic Whole Peeled Tomatoes',
    brand: 'Kisan Harvest',
    modelType: 'silver_can',
    frontUrl: '/product-images/silver-can-front.svg',
    backUrl: '/product-images/silver-can-back.svg',
  },
  {
    id: 'preset-rice',
    label: 'Vindhya Aged Basmati Rice Pouch (Missing Address Violation Sample)',
    productName: 'Aged Reserve Basmati Rice',
    brand: 'Vindhya Reserve',
    modelType: 'rice_pouch',
    frontUrl: '/product-images/basmati-pouch-front.svg',
    backUrl: '/product-images/basmati-pouch-front.svg',
    simulateViolation: true,
  },
];

export const NewInspectionPage: React.FC = () => {
  const { mode } = useAppMode();
  const { user } = useAuth();
  const { addInspection } = useDemoStore();
  const { pushToast } = useToast();
  const navigate = useNavigate();

  const frontInputRef = useRef<HTMLInputElement>(null);
  const backInputRef = useRef<HTMLInputElement>(null);

  const [productNameHint, setProductNameHint] = useState('');
  const [frontFile, setFrontFile] = useState<File | null>(null);
  const [backFile, setBackFile] = useState<File | null>(null);
  const [frontPreview, setFrontPreview] = useState<string | null>(null);
  const [backPreview, setBackPreview] = useState<string | null>(null);
  const [selectedPreset, setSelectedPreset] = useState<string>('preset-cocoa');

  const [analyzing, setAnalyzing] = useState(false);
  const [activeStepIdx, setActiveStepIdx] = useState<number>(-1);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [resultRecord, setResultRecord] = useState<InspectionRecord | null>(null);

  const validateAndAttach = (file: File, side: 'front' | 'back') => {
    const allowed = ['image/jpeg', 'image/png', 'image/webp', 'image/svg+xml'];
    if (!allowed.includes(file.type)) {
      setErrorMsg('Please select a valid PNG, JPG, WEBP, or SVG package image.');
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setErrorMsg('Image file must be smaller than 10 MB.');
      return;
    }
    setErrorMsg(null);
    const objectUrl = URL.createObjectURL(file);
    if (side === 'front') {
      setFrontFile(file);
      setFrontPreview(objectUrl);
    } else {
      setBackFile(file);
      setBackPreview(objectUrl);
    }
  };

  const handleLoadDemoSample = () => {
    const preset =
      DEMO_SAMPLE_PRESETS.find((p) => p.id === selectedPreset) ||
      DEMO_SAMPLE_PRESETS[0];
    setProductNameHint(preset.productName);
    setFrontPreview(preset.frontUrl);
    setBackPreview(preset.backUrl);
    setFrontFile(null);
    setBackFile(null);
    setResultRecord(null);
    setErrorMsg(null);
    pushToast(
      'Demo Sample Loaded',
      `Loaded studio label images for ${preset.productName}.`,
      'info'
    );
  };

  const handleAnalyze = async () => {
    setErrorMsg(null);

    if (mode === 'live' && !frontFile) {
      setErrorMsg('Please upload at least the front product label image to run OCR inspection.');
      return;
    }
    if (mode === 'demo' && !frontPreview) {
      setErrorMsg('Upload a label image or click "Load Sample Images" to run a demo inspection.');
      return;
    }

    setAnalyzing(true);
    setActiveStepIdx(0);

    try {
      if (mode === 'live' && frontFile) {
        setActiveStepIdx(1);
        const timer1 = window.setTimeout(() => setActiveStepIdx(2), 900);
        const timer2 = window.setTimeout(() => setActiveStepIdx(3), 1800);
        const record = await inspectionService.analyzeProductLabel({
          frontImage: frontFile,
          backImage: backFile,
          productNameHint: productNameHint.trim() || undefined,
        });
        window.clearTimeout(timer1);
        window.clearTimeout(timer2);
        setActiveStepIdx(4);
        setResultRecord(record);
        pushToast('Inspection Complete', `Recorded inspection ${record.id}.`, 'success');
        return;
      }

      // Demo Mode staged visual progression
      for (let step = 1; step <= 4; step++) {
        await new Promise((r) => setTimeout(r, 520));
        setActiveStepIdx(step);
      }

      const preset =
        DEMO_SAMPLE_PRESETS.find((p) => p.id === selectedPreset) ||
        DEMO_SAMPLE_PRESETS[0];
      const isViolation = Boolean(preset.simulateViolation && !frontFile);
      const id = `INS-DEMO-${Math.floor(1000 + Math.random() * 8999)}`;

      const created: InspectionRecord = {
        id,
        product_name:
          productNameHint.trim() ||
          (frontFile ? frontFile.name.replace(/\.[^.]+$/, '') : preset.productName),
        brand: frontFile ? 'Submitted Package' : preset.brand,
        category: 'Packaged Food',
        batch_number: isViolation ? 'VR-1140' : 'SP-2612',
        officer_id: user?.id || 'usr-officer-01',
        officer_name: user?.full_name || 'Customs Officer (Demo)',
        inspected_at: new Date().toISOString(),
        status: isViolation ? 'non_compliant' : 'compliant',
        compliance_score: isViolation ? 58 : 96,
        front_image_url: frontPreview || '/product-images/cocoa-creme-front.svg',
        back_image_url: backPreview || frontPreview || '/product-images/cocoa-creme-back.svg',
        model_type: frontFile ? 'cookie_packet' : preset.modelType,
        source: 'demo_simulation',
        ocr_warnings: frontFile
          ? [
              'DEMO MODE: Local image preview analysed via client simulation — connect Live Backend for real OCR extraction.',
            ]
          : undefined,
        ai_summary: isViolation
          ? 'DEMO SIMULATION: Missing complete manufacturer postal address and consumer care contact under Legal Metrology Rules 2011.'
          : 'DEMO SIMULATION: Mandatory declarations verified against sample Indian Legal Metrology & FSSAI checklists.',
        extracted_data: {
          product_name: productNameHint.trim() || preset.productName,
          brand: preset.brand,
          manufacturer: isViolation
            ? 'Vindhya Grain Mills LLP'
            : 'Sahyadri Confectionery Ltd.',
          manufacturer_address: isViolation
            ? null
            : 'Plot 14, MIDC Chakan, Pune - 410501',
          net_quantity: isViolation ? '1 kg' : '150 g',
          mrp: isViolation ? '₹195.00' : '₹45.00 (Incl. of all taxes)',
          batch_number: isViolation ? 'VR-1140' : 'CC-2609',
          manufacturing_date: '10/2026',
          expiry_date: '07/2027',
          ingredients: isViolation
            ? '100% Aged Basmati Rice'
            : 'Refined Wheat Flour (52%), Sugar, Edible Veg Oil, Cocoa Solids (9%).',
          veg_non_veg: 'Vegetarian (Green Dot)',
          fssai_license: isViolation ? '10821005000314' : '10019022008741',
          ocr_confidence: isViolation ? 0.91 : 0.96,
        },
        declaration_zones: [
          {
            field: 'net_quantity',
            label: 'Net Quantity',
            value: isViolation ? '1 kg' : '150 g',
            verified: true,
            side: 'front',
            anchor3D: [-0.36, -0.45, 0.25],
            hotspot2D: { x: 30, y: 72 },
          },
          {
            field: 'mrp',
            label: 'MRP',
            value: isViolation ? '₹195.00' : '₹45.00',
            verified: true,
            side: 'front',
            anchor3D: [0.36, -0.45, 0.25],
            hotspot2D: { x: 70, y: 72 },
          },
          {
            field: 'manufacturer_address',
            label: 'Manufacturer Address',
            value: isViolation ? null : 'MIDC Chakan, Pune 410501',
            verified: !isViolation,
            side: 'back',
            anchor3D: [0, -0.05, -0.25],
            hotspot2D: { x: 50, y: 54 },
            issue: isViolation ? 'Address incomplete on label' : undefined,
          },
        ],
        checks: [
          {
            id: 'sim-1',
            field: 'net_quantity',
            title: 'Net Quantity Declaration',
            status: 'passed',
            extracted_value: isViolation ? '1 kg' : '150 g',
            expected_requirement: 'Standard metric units required.',
            regulatory_reference: 'Legal Metrology (Packaged Commodities) Rules, 2011 — Rule 6(1)(c)',
          },
          {
            id: 'sim-2',
            field: 'fssai_license',
            title: '14-Digit FSSAI Licence Number',
            status: 'passed',
            extracted_value: isViolation ? '10821005000314' : '10019022008741',
            expected_requirement: 'Valid 14-digit FSSAI licence.',
            regulatory_reference: 'FSS (Labelling and Display) Regulations, 2020 — Reg. 5(8)',
          },
          {
            id: 'sim-3',
            field: 'manufacturer_address',
            title: 'Manufacturer Postal Address',
            status: isViolation ? 'failed' : 'passed',
            extracted_value: isViolation ? null : 'Plot 14, MIDC Chakan, Pune - 410501',
            expected_requirement: 'Complete manufacturer/packer address with PIN.',
            regulatory_reference: 'Legal Metrology (Packaged Commodities) Rules, 2011 — Rule 6(1)(a)',
            explanation: isViolation
              ? 'Complete postal address missing from simulated sample artwork.'
              : 'Complete address extracted and verified.',
          },
        ],
      };

      addInspection(created);
      setResultRecord(created);
      pushToast('Demo Inspection Ready', `Generated demo record ${created.id}.`, 'success');
    } catch (err: unknown) {
      setErrorMsg(
        (err as { message?: string })?.message ||
          'Inspection request failed. Verify backend OCR service.'
      );
      setActiveStepIdx(-1);
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        kicker="Customs Officer Workflow"
        title="New Label Inspection"
        subtitle="Upload front and back product packaging photographs to extract declarations and run regulatory checks."
      />

      {/* Step 1: Upload Images */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sand pb-4">
          <div>
            <h2 className="font-serif text-lg font-bold text-mahogany">
              Step 1 — Upload Product Label Images
            </h2>
            <p className="text-xs text-charcoal/75">
              Provide crisp front and back packaging images (PNG, JPG, WEBP up to 10 MB).
            </p>
          </div>
          {mode === 'demo' && (
            <div className="flex flex-wrap items-center gap-2">
              <div className="w-64">
                <Select
                  aria-label="Choose demo package sample"
                  value={selectedPreset}
                  onChange={(e) => setSelectedPreset(e.target.value)}
                  options={DEMO_SAMPLE_PRESETS.map((p) => ({
                    value: p.id,
                    label: p.label,
                  }))}
                />
              </div>
              <Button
                variant="secondary"
                size="md"
                leftIcon={<FlaskConical className="h-4 w-4 text-burntOrange" />}
                onClick={handleLoadDemoSample}
              >
                Load Sample Images
              </Button>
            </div>
          )}
        </div>

        <div className="mt-5 grid grid-cols-1 gap-5 md:grid-cols-2">
          {/* Front Label Uploader */}
          <div>
            <label className="mb-2 block text-xs font-semibold uppercase tracking-wide text-mahogany">
              Front Label Image *
            </label>
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const f = e.dataTransfer.files?.[0];
                if (f) validateAndAttach(f, 'front');
              }}
              className="flex min-h-[240px] flex-col items-center justify-center rounded-md border-2 border-dashed border-mutedBeige bg-ivory/70 p-4 text-center transition-colors hover:border-burntOrange"
            >
              {frontPreview ? (
                <div className="w-full space-y-3">
                  <img
                    src={frontPreview}
                    alt="Front label preview"
                    className="mx-auto max-h-44 rounded border border-sand bg-cream object-contain"
                  />
                  <div className="flex items-center justify-center gap-2">
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => frontInputRef.current?.click()}
                    >
                      Replace
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      leftIcon={<Trash2 className="h-3.5 w-3.5" />}
                      onClick={() => {
                        setFrontFile(null);
                        setFrontPreview(null);
                      }}
                    >
                      Remove
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="space-y-2">
                  <UploadCloud className="mx-auto h-8 w-8 text-terracotta" />
                  <p className="text-sm font-medium text-mahogany">
                    Drag &amp; drop front label image
                  </p>
                  <p className="text-xs text-charcoal/65">
                    or browse from your computer
                  </p>
                  <Button
                    size="sm"
                    variant="outline"
                    leftIcon={<FileImage className="h-3.5 w-3.5" />}
                    onClick={() => frontInputRef.current?.click()}
                  >
                    Select Front Image
                  </Button>
                </div>
              )}
              <input
                ref={frontInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) validateAndAttach(f, 'front');
                }}
              />
            </div>
          </div>

          {/* Back Label Uploader */}
          <div>
            <label className="mb-2 block text-xs font-semibold uppercase tracking-wide text-mahogany">
              Back Label Image (Ingredients, Batch, Manufacturer)
            </label>
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const f = e.dataTransfer.files?.[0];
                if (f) validateAndAttach(f, 'back');
              }}
              className="flex min-h-[240px] flex-col items-center justify-center rounded-md border-2 border-dashed border-mutedBeige bg-ivory/70 p-4 text-center transition-colors hover:border-burntOrange"
            >
              {backPreview ? (
                <div className="w-full space-y-3">
                  <img
                    src={backPreview}
                    alt="Back label preview"
                    className="mx-auto max-h-44 rounded border border-sand bg-cream object-contain"
                  />
                  <div className="flex items-center justify-center gap-2">
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => backInputRef.current?.click()}
                    >
                      Replace
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      leftIcon={<Trash2 className="h-3.5 w-3.5" />}
                      onClick={() => {
                        setBackFile(null);
                        setBackPreview(null);
                      }}
                    >
                      Remove
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="space-y-2">
                  <UploadCloud className="mx-auto h-8 w-8 text-terracotta/80" />
                  <p className="text-sm font-medium text-mahogany">
                    Drag &amp; drop back label image
                  </p>
                  <p className="text-xs text-charcoal/65">
                    Recommended for full manufacturer &amp; ingredient checks
                  </p>
                  <Button
                    size="sm"
                    variant="outline"
                    leftIcon={<FileImage className="h-3.5 w-3.5" />}
                    onClick={() => backInputRef.current?.click()}
                  >
                    Select Back Image
                  </Button>
                </div>
              )}
              <input
                ref={backInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) validateAndAttach(f, 'back');
                }}
              />
            </div>
          </div>
        </div>

        <div className="mt-5 flex flex-col gap-4 border-t border-sand pt-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="w-full sm:max-w-md">
            <Input
              label="Optional Product Name Reference"
              placeholder="e.g. Cocoa Crème Cookies 150g"
              value={productNameHint}
              onChange={(e) => setProductNameHint(e.target.value)}
            />
          </div>
          <Button
            variant="primary"
            size="lg"
            loading={analyzing}
            leftIcon={<ScanLine className="h-4 w-4" />}
            onClick={handleAnalyze}
          >
            {mode === 'demo' ? 'Analyse Product (Demo)' : 'Analyse Product'}
          </Button>
        </div>

        {errorMsg && (
          <div
            role="alert"
            className="mt-4 rounded border border-status-violationBorder bg-status-violationBg px-3.5 py-2.5 text-xs text-status-violation"
          >
            {errorMsg}
          </div>
        )}
      </Card>

      {/* Step 2: Progress Stepper */}
      {activeStepIdx >= 0 && (
        <Card>
          <h2 className="font-serif text-lg font-bold text-mahogany">
            Step 2 — Inspection Pipeline Status
          </h2>
          <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-5">
            {PIPELINE_STEPS.map((label, idx) => {
              const done = idx <= activeStepIdx;
              const current = idx === activeStepIdx && analyzing;
              return (
                <div
                  key={label}
                  className={`flex items-center gap-2 rounded border px-3 py-2.5 text-xs font-medium transition-colors ${
                    done
                      ? 'border-status-compliantBorder bg-status-compliantBg text-status-compliant'
                      : 'border-sand bg-ivory text-charcoal/60'
                  }`}
                >
                  <CheckCircle2
                    className={`h-4 w-4 shrink-0 ${
                      current ? 'animate-pulse text-burntOrange' : ''
                    }`}
                  />
                  <span>{label}</span>
                </div>
              );
            })}
          </div>
        </Card>
      )}

      {/* Step 3 & 4: Extracted Information & Compliance Outcome */}
      {resultRecord && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card>
            <div className="flex items-center justify-between border-b border-sand pb-3">
              <h2 className="font-serif text-lg font-bold text-mahogany">
                Step 3 — Extracted Declarations
              </h2>
              <span className="text-xs font-medium text-terracotta">
                {resultRecord.extracted_data.ocr_confidence != null
                  ? `OCR Confidence: ${Math.round(
                      resultRecord.extracted_data.ocr_confidence * 100
                    )}%`
                  : ''}
              </span>
            </div>
            <dl className="mt-4 grid grid-cols-1 gap-2.5 text-xs sm:grid-cols-2">
              {[
                ['Product Name', resultRecord.extracted_data.product_name],
                ['Brand', resultRecord.extracted_data.brand],
                ['Manufacturer', resultRecord.extracted_data.manufacturer],
                ['Address', resultRecord.extracted_data.manufacturer_address],
                ['Net Quantity', resultRecord.extracted_data.net_quantity],
                ['MRP', resultRecord.extracted_data.mrp],
                ['Batch Number', resultRecord.extracted_data.batch_number],
                ['Mfg Date', resultRecord.extracted_data.manufacturing_date],
                ['Expiry / Best Before', resultRecord.extracted_data.expiry_date],
                ['FSSAI Licence', resultRecord.extracted_data.fssai_license],
                ['Veg / Non-Veg', resultRecord.extracted_data.veg_non_veg],
                ['Ingredients', resultRecord.extracted_data.ingredients],
              ].map(([k, v]) => (
                <div
                  key={k}
                  className="rounded border border-sand bg-ivory/60 px-3 py-2"
                >
                  <dt className="text-[10px] font-semibold uppercase tracking-wider text-mahogany/70">
                    {k}
                  </dt>
                  <dd
                    className={`mt-0.5 font-medium ${
                      v ? 'text-charcoal' : 'text-status-violation italic'
                    }`}
                  >
                    {v || 'Missing / Not extracted'}
                  </dd>
                </div>
              ))}
            </dl>
          </Card>

          <Card>
            <div className="flex items-center justify-between border-b border-sand pb-3">
              <h2 className="font-serif text-lg font-bold text-mahogany">
                Step 4 — Compliance Verdict
              </h2>
              <StatusBadge status={resultRecord.status} />
            </div>

            {resultRecord.ocr_warnings && resultRecord.ocr_warnings.length > 0 && (
              <div className="mt-4 flex items-start gap-2 rounded border border-status-warningBorder bg-status-warningBg p-3 text-xs text-status-warning">
                <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                <div>{resultRecord.ocr_warnings.join(' ')}</div>
              </div>
            )}

            <div className="mt-4 space-y-2.5">
              {resultRecord.checks.map((chk) => (
                <div
                  key={chk.id}
                  className="flex items-start justify-between gap-3 rounded border border-sand bg-ivory/70 p-3"
                >
                  <div>
                    <p className="text-xs font-semibold text-mahogany">{chk.title}</p>
                    <p className="mt-0.5 text-[11px] text-charcoal/75">
                      {chk.regulatory_reference}
                    </p>
                  </div>
                  <StatusBadge status={chk.status} />
                </div>
              ))}
            </div>

            <div className="mt-5 flex justify-end">
              <Button
                variant="primary"
                rightIcon={<ArrowRight className="h-4 w-4" />}
                onClick={() => navigate(`/officer/inspections/${resultRecord.id}`)}
              >
                Open Full 3D Inspection Result &amp; PDF
              </Button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};
