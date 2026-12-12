import React, { useState } from 'react';
import { ZoomIn, ZoomOut } from 'lucide-react';
import type { DeclarationZone } from '../../types';

interface ProductImageViewerProps {
  productName: string;
  frontImageUrl: string;
  backImageUrl?: string;
  activeSide?: 'front' | 'back';
  onSideChange?: (side: 'front' | 'back') => void;
  selectedZone?: DeclarationZone;
}

export const ProductImageViewer: React.FC<ProductImageViewerProps> = ({
  productName,
  frontImageUrl,
  backImageUrl,
  activeSide,
  onSideChange,
  selectedZone,
}) => {
  const [internalSide, setInternalSide] = useState<'front' | 'back'>('front');
  const [zoomed, setZoomed] = useState(false);

  const side = activeSide ?? internalSide;
  const setSide = (next: 'front' | 'back') => {
    if (onSideChange) onSideChange(next);
    else setInternalSide(next);
  };

  const activeSrc =
    side === 'back' && backImageUrl ? backImageUrl : frontImageUrl;

  return (
    <div className="rounded-md border border-sand bg-ivory/70 overflow-hidden">
      <div className="relative flex aspect-square max-h-[340px] w-full items-center justify-center overflow-hidden bg-ivory">
        <img
          src={activeSrc}
          alt={`${productName} (${side} view)`}
          className={`h-full w-full object-contain transition-transform duration-300 ${
            zoomed ? 'scale-125' : 'scale-100'
          }`}
        />

        {selectedZone && selectedZone.side === side && (
          <div
            className="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2"
            style={{
              left: `${selectedZone.hotspot2D.x}%`,
              top: `${selectedZone.hotspot2D.y}%`,
            }}
          >
            <div className="flex items-center gap-1.5 rounded border border-burntOrange bg-cream/95 px-2.5 py-1 text-xs shadow-elevated">
              <span
                className={`h-2 w-2 rounded-full ${
                  selectedZone.verified ? 'bg-status-compliant' : 'bg-status-violation'
                }`}
              />
              <span className="font-semibold text-mahogany">{selectedZone.label}</span>
            </div>
          </div>
        )}

        <button
          type="button"
          onClick={() => setZoomed((z) => !z)}
          aria-label={zoomed ? 'Zoom out product image' : 'Zoom in product image'}
          className="absolute bottom-2.5 right-2.5 rounded border border-sand bg-cream/90 p-2 text-mahogany shadow-sm hover:bg-vanilla"
        >
          {zoomed ? <ZoomOut className="h-4 w-4" /> : <ZoomIn className="h-4 w-4" />}
        </button>
      </div>

      {backImageUrl && (
        <div className="flex border-t border-sand bg-cream">
          <button
            type="button"
            onClick={() => setSide('front')}
            className={`flex-1 py-2 text-xs font-semibold transition-colors ${
              side === 'front'
                ? 'bg-vanilla text-terracotta'
                : 'text-mahogany/70 hover:bg-vanilla/50'
            }`}
          >
            Front Label
          </button>
          <button
            type="button"
            onClick={() => setSide('back')}
            className={`flex-1 border-l border-sand py-2 text-xs font-semibold transition-colors ${
              side === 'back'
                ? 'bg-vanilla text-terracotta'
                : 'text-mahogany/70 hover:bg-vanilla/50'
            }`}
          >
            Back Label
          </button>
        </div>
      )}
    </div>
  );
};
