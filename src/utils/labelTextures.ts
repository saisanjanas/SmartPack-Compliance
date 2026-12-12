import * as THREE from 'three';
import type { DeclarationFieldKey, DeclarationZone, PackageModelType } from '../types';

export interface PackageTextureInput {
  modelType: PackageModelType;
  productName: string;
  brand: string;
  netQuantity?: string | null;
  mrp?: string | null;
  manufacturer?: string | null;
  ingredients?: string | null;
  fssai?: string | null;
  batchNumber?: string | null;
  mfgDate?: string | null;
  expiryDate?: string | null;
  selectedField?: DeclarationFieldKey | null;
  declarationZones?: DeclarationZone[];
}

function drawHighlightBox(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  active: boolean,
  verified: boolean | undefined
) {
  if (!active) return;
  ctx.save();
  ctx.fillStyle =
    verified === false
      ? 'rgba(150, 50, 40, 0.18)'
      : 'rgba(255, 177, 66, 0.28)';
  ctx.strokeStyle = verified === false ? '#963228' : '#C65A27';
  ctx.lineWidth = 6;
  ctx.setLineDash([12, 6]);
  ctx.fillRect(x, y, w, h);
  ctx.strokeRect(x, y, w, h);
  ctx.restore();
}

export function createPackageTexture(
  side: 'front' | 'back',
  input: PackageTextureInput
): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 1024;
  canvas.height = 1024;
  const ctx = canvas.getContext('2d')!;

  const palette = {
    cookie_packet: { base: '#35201D', accent: '#FFF0DA', trim: '#C65A27' },
    silver_can: { base: '#FFF7EB', accent: '#8B3B20', trim: '#C65A27' },
    amber_jar: { base: '#FFF8ED', accent: '#8B3B20', trim: '#FFB142' },
    rice_pouch: { base: '#E8D3B5', accent: '#FFF7EB', trim: '#8B3B20' },
  }[input.modelType];

  // Background paper/foil fill
  ctx.fillStyle = palette.base;
  ctx.fillRect(0, 0, 1024, 1024);

  // Inner printed panel
  ctx.fillStyle = input.modelType === 'cookie_packet' ? '#FFF0DA' : '#FFF7EB';
  ctx.fillRect(56, 68, 912, 888);

  // Header strip
  ctx.fillStyle = input.modelType === 'cookie_packet' ? '#35201D' : '#8B3B20';
  ctx.fillRect(56, 68, 912, 130);

  // Footer strip
  ctx.fillStyle = palette.trim;
  ctx.fillRect(56, 912, 912, 44);

  const isSelected = (field: DeclarationFieldKey) => input.selectedField === field;
  const zoneStatus = (field: DeclarationFieldKey) =>
    input.declarationZones?.find((z) => z.field === field)?.verified;

  if (side === 'front') {
    // Brand & Product Title
    ctx.fillStyle = '#FFB142';
    ctx.font = '700 28px "DM Sans", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(input.brand.toUpperCase(), 512, 128);

    ctx.fillStyle = '#FFF7EB';
    ctx.font = '700 42px "Playfair Display", Georgia, serif';
    ctx.fillText(input.productName, 512, 178);

    // Veg symbol top-right
    ctx.fillStyle = '#FFF7EB';
    ctx.strokeStyle = '#2E6B47';
    ctx.lineWidth = 6;
    ctx.fillRect(862, 232, 64, 64);
    ctx.strokeRect(862, 232, 64, 64);
    ctx.fillStyle = '#2E6B47';
    ctx.beginPath();
    ctx.arc(894, 264, 18, 0, Math.PI * 2);
    ctx.fill();
    drawHighlightBox(ctx, 850, 220, 88, 88, isSelected('veg_non_veg'), zoneStatus('veg_non_veg'));

    // Central editorial emblem
    ctx.fillStyle = '#F5E5CB';
    ctx.beginPath();
    ctx.arc(512, 452, 155, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#C65A27';
    ctx.lineWidth = 4;
    ctx.stroke();

    ctx.fillStyle = '#442222';
    ctx.font = '700 46px "Playfair Display", Georgia, serif';
    ctx.fillText(input.productName.split(' ').slice(0, 2).join(' '), 512, 446);
    ctx.fillStyle = '#8B3B20';
    ctx.font = '600 26px "DM Sans", sans-serif';
    ctx.fillText(input.brand, 512, 496);
    drawHighlightBox(ctx, 220, 280, 584, 344, isSelected('product_name') || isSelected('brand'), true);

    // Net Quantity block
    ctx.fillStyle = '#F5E5CB';
    ctx.fillRect(108, 672, 380, 108);
    ctx.strokeStyle = '#D5BFA0';
    ctx.lineWidth = 3;
    ctx.strokeRect(108, 672, 380, 108);
    ctx.textAlign = 'left';
    ctx.fillStyle = '#8B3B20';
    ctx.font = '700 22px "DM Sans", sans-serif';
    ctx.fillText('NET QUANTITY', 132, 712);
    ctx.fillStyle = '#211F20';
    ctx.font = '700 38px "DM Sans", sans-serif';
    ctx.fillText(input.netQuantity || 'Not Declared', 132, 758);
    drawHighlightBox(ctx, 100, 664, 396, 124, isSelected('net_quantity'), zoneStatus('net_quantity'));

    // MRP block
    ctx.fillStyle = '#F5E5CB';
    ctx.fillRect(536, 672, 380, 108);
    ctx.strokeStyle = '#D5BFA0';
    ctx.strokeRect(536, 672, 380, 108);
    ctx.fillStyle = '#8B3B20';
    ctx.font = '700 22px "DM Sans", sans-serif';
    ctx.fillText('MAX RETAIL PRICE (MRP)', 560, 712);
    ctx.fillStyle = '#211F20';
    ctx.font = '700 36px "DM Sans", sans-serif';
    ctx.fillText(input.mrp || 'Missing MRP', 560, 758);
    drawHighlightBox(ctx, 528, 664, 396, 124, isSelected('mrp'), zoneStatus('mrp'));

    // FSSAI footer line
    ctx.textAlign = 'center';
    ctx.fillStyle = '#442222';
    ctx.font = '700 26px "DM Sans", sans-serif';
    ctx.fillText(
      `FSSAI Lic. No. ${input.fssai || 'Pending Verification'}`,
      512,
      860
    );
    drawHighlightBox(ctx, 160, 816, 704, 68, isSelected('fssai_license'), zoneStatus('fssai_license'));
  } else {
    // BACK PANEL: Ingredients, Manufacturer, Batch/Dates, FSSAI, Barcode
    ctx.fillStyle = '#FFF7EB';
    ctx.font = '700 32px "Playfair Display", Georgia, serif';
    ctx.textAlign = 'left';
    ctx.fillText('REGULATORY DECLARATIONS (BACK)', 96, 146);

    // Ingredients section
    ctx.fillStyle = '#F5E5CB';
    ctx.fillRect(96, 232, 832, 194);
    ctx.strokeStyle = '#D5BFA0';
    ctx.lineWidth = 2;
    ctx.strokeRect(96, 232, 832, 194);
    ctx.fillStyle = '#8B3B20';
    ctx.font = '700 22px "DM Sans", sans-serif';
    ctx.fillText('INGREDIENTS', 120, 272);
    ctx.fillStyle = '#211F20';
    ctx.font = '500 23px "DM Sans", sans-serif';
    const ingText = input.ingredients || 'Ingredients declaration not extracted.';
    const words = ingText.split(' ');
    let line = '';
    let ly = 314;
    for (const w of words) {
      if ((line + w).length > 54) {
        ctx.fillText(line.trim(), 120, ly);
        line = w + ' ';
        ly += 34;
        if (ly > 406) break;
      } else {
        line += w + ' ';
      }
    }
    if (line.trim() && ly <= 406) ctx.fillText(line.trim(), 120, ly);
    drawHighlightBox(ctx, 88, 224, 848, 210, isSelected('ingredients'), zoneStatus('ingredients'));

    // Manufacturer section
    ctx.fillStyle = '#F5E5CB';
    ctx.fillRect(96, 454, 832, 164);
    ctx.strokeRect(96, 454, 832, 164);
    ctx.fillStyle = '#8B3B20';
    ctx.font = '700 22px "DM Sans", sans-serif';
    ctx.fillText('MANUFACTURER / PACKER DETAILS', 120, 494);
    ctx.fillStyle = '#211F20';
    ctx.font = '600 24px "DM Sans", sans-serif';
    ctx.fillText(input.manufacturer || 'Manufacturer Not Specified', 120, 540);
    ctx.font = '500 21px "DM Sans", sans-serif';
    ctx.fillText(`FSSAI Lic: ${input.fssai || 'Not Detected'}`, 120, 582);
    drawHighlightBox(
      ctx,
      88,
      446,
      848,
      180,
      isSelected('manufacturer') || isSelected('manufacturer_address'),
      zoneStatus('manufacturer')
    );

    // Batch / Dates section
    ctx.fillStyle = '#F5E5CB';
    ctx.fillRect(96, 646, 512, 214);
    ctx.strokeRect(96, 646, 512, 214);
    ctx.fillStyle = '#8B3B20';
    ctx.font = '700 22px "DM Sans", sans-serif';
    ctx.fillText('BATCH & DATE MARKINGS', 120, 686);
    ctx.fillStyle = '#211F20';
    ctx.font = '600 24px "DM Sans", sans-serif';
    ctx.fillText(`Batch No: ${input.batchNumber || '—'}`, 120, 734);
    ctx.fillText(`Mfg Date: ${input.mfgDate || '—'}`, 120, 778);
    ctx.fillText(`Best Before / Exp: ${input.expiryDate || '—'}`, 120, 822);
    drawHighlightBox(
      ctx,
      88,
      638,
      528,
      230,
      isSelected('batch_number') ||
        isSelected('manufacturing_date') ||
        isSelected('expiry_date'),
      zoneStatus('expiry_date')
    );

    // Barcode block on right
    ctx.fillStyle = '#FFFFFF';
    ctx.fillRect(634, 654, 286, 198);
    ctx.strokeStyle = '#D5BFA0';
    ctx.strokeRect(634, 654, 286, 198);
    ctx.fillStyle = '#211F20';
    let bx = 654;
    const widths = [4, 2, 7, 3, 4, 6, 2, 8, 3, 5, 2, 7, 4, 2, 6, 3, 4, 5, 2, 7];
    widths.forEach((bw, idx) => {
      if (idx % 2 === 0 && bx + bw < 902) {
        ctx.fillRect(bx, 678, bw * 1.8, 126);
      }
      bx += bw * 1.8 + 3.4;
    });
    ctx.font = '600 20px monospace';
    ctx.fillText('8 901425 008412', 668, 834);
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  texture.needsUpdate = true;
  return texture;
}
