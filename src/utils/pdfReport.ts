import jsPDF from 'jspdf';
import { inspectionService } from '../services/inspectionService';
import type { InspectionRecord } from '../types';
import { formatComplianceLabel, formatDateTime } from './formatters';

export function downloadInspectionPdfReport(inspection: InspectionRecord): void {
  if (inspection.source === 'live_api') {
    void inspectionService.downloadLiveReportPdf(inspection.id).catch((err) => {
      console.error('Live PDF download failed:', err);
    });
    return;
  }
  const doc = new jsPDF({ unit: 'pt', format: 'a4' });
  const pageWidth = doc.internal.pageSize.getWidth();
  const pageHeight = doc.internal.pageSize.getHeight();
  const margin = 44;
  let y = 46;

  // Editorial Warm Ivory header band
  doc.setFillColor(53, 32, 29); // Dark Cocoa #35201D
  doc.rect(0, 0, pageWidth, 86, 'F');

  doc.setTextColor(255, 177, 66); // Golden Amber #FFB142
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(9);
  doc.text('SMARTPACK COMPLIANCE  •  PACKAGING COMPLIANCE INTELLIGENCE', margin, 32);

  doc.setTextColor(255, 247, 235); // Cream White
  doc.setFont('times', 'bold');
  doc.setFontSize(20);
  doc.text('Formal Packaging Inspection Report', margin, 58);

  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9);
  doc.text(`Inspection ID: ${inspection.id}`, pageWidth - margin, 36, { align: 'right' });
  doc.text(
    inspection.source === 'demo_simulation'
      ? 'MODE: DEMONSTRATION RECORD'
      : 'MODE: LIVE REGULATORY RECORD',
    pageWidth - margin,
    54,
    { align: 'right' }
  );

  y = 112;

  // Demo disclaimer banner if simulation
  if (inspection.source === 'demo_simulation') {
    doc.setFillColor(253, 242, 220);
    doc.setDrawColor(236, 203, 142);
    doc.roundedRect(margin, y, pageWidth - margin * 2, 26, 3, 3, 'FD');
    doc.setTextColor(158, 97, 20);
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(8.5);
    doc.text(
      'DEMONSTRATION DATA NOTICE: Generated from sample demonstration records. Not an official statutory order.',
      margin + 10,
      y + 16
    );
    y += 40;
  }

  // Product & Inspection Metadata Summary
  doc.setFillColor(255, 247, 235);
  doc.setDrawColor(232, 211, 181);
  doc.roundedRect(margin, y, pageWidth - margin * 2, 92, 4, 4, 'FD');

  doc.setTextColor(68, 34, 34); // Deep Mahogany
  doc.setFont('times', 'bold');
  doc.setFontSize(14);
  doc.text(inspection.product_name, margin + 14, y + 24);

  doc.setFont('helvetica', 'normal');
  doc.setFontSize(9.5);
  doc.setTextColor(33, 31, 32);
  doc.text(`Brand: ${inspection.brand || '—'}`, margin + 14, y + 44);
  doc.text(`Category: ${inspection.category || 'Packaged Food'}`, margin + 14, y + 60);
  doc.text(`Batch Number: ${inspection.batch_number || '—'}`, margin + 14, y + 76);

  doc.text(`Officer: ${inspection.officer_name}`, pageWidth / 2 + 12, y + 44);
  doc.text(
    `Date: ${formatDateTime(inspection.inspected_at)}`,
    pageWidth / 2 + 12,
    y + 60
  );
  doc.setFont('helvetica', 'bold');
  doc.text(
    `Status: ${formatComplianceLabel(inspection.status)}${
      inspection.compliance_score != null ? ` (${inspection.compliance_score}%)` : ''
    }`,
    pageWidth / 2 + 12,
    y + 76
  );

  y += 114;

  // Extracted Declarations Section
  doc.setTextColor(68, 34, 34);
  doc.setFont('times', 'bold');
  doc.setFontSize(13);
  doc.text('Extracted Label Declarations', margin, y);
  y += 14;

  const ed = inspection.extracted_data;
  const rows: Array<[string, string]> = [
    ['Product Name', ed.product_name || 'Not extracted'],
    ['Brand', ed.brand || 'Not extracted'],
    ['Manufacturer', ed.manufacturer || 'Not extracted'],
    ['Manufacturer Address', ed.manufacturer_address || 'Not extracted'],
    ['Net Quantity', ed.net_quantity || 'Not extracted'],
    ['MRP (Retail Price)', ed.mrp || 'Not extracted'],
    ['Batch / Lot Number', ed.batch_number || 'Not extracted'],
    ['Manufacturing Date', ed.manufacturing_date || 'Not extracted'],
    ['Expiry / Best Before', ed.expiry_date || 'Not extracted'],
    ['FSSAI Licence', ed.fssai_license || 'Not extracted'],
    ['Veg / Non-Veg Symbol', ed.veg_non_veg || 'Not extracted'],
    ['Ingredients', ed.ingredients || 'Not extracted'],
  ];

  doc.setFontSize(8.8);
  for (const [label, value] of rows) {
    if (y > pageHeight - 80) {
      doc.addPage();
      y = 50;
    }
    doc.setFillColor(245, 229, 203);
    doc.rect(margin, y, 155, 20, 'F');
    doc.setDrawColor(232, 211, 181);
    doc.rect(margin, y, pageWidth - margin * 2, 20, 'S');
    doc.setFont('helvetica', 'bold');
    doc.setTextColor(68, 34, 34);
    doc.text(label, margin + 8, y + 13);

    doc.setFont('helvetica', 'normal');
    doc.setTextColor(33, 31, 32);
    const clipped = value.length > 74 ? `${value.slice(0, 71)}...` : value;
    doc.text(clipped, margin + 165, y + 13);
    y += 20;
  }

  y += 22;

  // Compliance Checks & Violations
  if (y > pageHeight - 120) {
    doc.addPage();
    y = 50;
  }
  doc.setTextColor(68, 34, 34);
  doc.setFont('times', 'bold');
  doc.setFontSize(13);
  doc.text('Compliance Checks & Regulatory Findings', margin, y);
  y += 16;

  for (const chk of inspection.checks) {
    if (y > pageHeight - 95) {
      doc.addPage();
      y = 50;
    }
    const isFail = chk.status === 'failed' || chk.status === 'missing';
    const isWarn = chk.status === 'warning' || chk.status === 'ocr_unreadable';

    doc.setFillColor(isFail ? 249 : isWarn ? 253 : 230, isFail ? 229 : isWarn ? 242 : 241, isFail ? 227 : isWarn ? 220 : 234);
    doc.setDrawColor(213, 191, 160);
    doc.roundedRect(margin, y, pageWidth - margin * 2, 54, 3, 3, 'FD');

    doc.setFont('helvetica', 'bold');
    doc.setFontSize(9.5);
    doc.setTextColor(isFail ? 150 : isWarn ? 158 : 46, isFail ? 50 : isWarn ? 97 : 107, isFail ? 40 : isWarn ? 20 : 71);
    doc.text(`[${chk.status.toUpperCase()}] ${chk.title}`, margin + 10, y + 16);

    doc.setFont('helvetica', 'normal');
    doc.setFontSize(8.5);
    doc.setTextColor(33, 31, 32);
    const refText = chk.regulatory_reference ? `Ref: ${chk.regulatory_reference}` : 'Ref: Standard Packaging Check';
    doc.text(refText, margin + 10, y + 31);

    const note = chk.explanation || chk.expected_requirement;
    const clippedNote = note.length > 96 ? `${note.slice(0, 93)}...` : note;
    doc.text(clippedNote, margin + 10, y + 45);

    y += 62;
  }

  // Footer
  doc.setFontSize(8);
  doc.setTextColor(120, 100, 90);
  doc.text(
    `Generated by SmartPack Compliance Platform on ${formatDateTime(new Date().toISOString())}`,
    margin,
    pageHeight - 26
  );

  doc.save(`${inspection.id}-SmartPack-Report.pdf`);
}
