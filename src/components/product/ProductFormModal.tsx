import React, { useEffect, useRef, useState } from 'react';
import { UploadCloud } from 'lucide-react';
import { Button } from '../common/Button';
import { Input, Select } from '../common/FormControls';
import { Modal } from '../common/Modal';
import type { PackageModelType, Product } from '../../types';

export interface ProductFormValues {
  name: string;
  brand: string;
  category: string;
  manufacturer: string;
  manufacturer_address: string;
  batch_number: string;
  quantity: number;
  net_quantity_declared: string;
  mrp: string;
  manufacturing_date: string;
  expiry_date: string;
  fssai_license: string;
  model_type: PackageModelType;
  front_image_url: string;
  imageFile?: File | null;
}

interface ProductFormModalProps {
  open: boolean;
  onClose: () => void;
  initialProduct?: Product | null;
  onSubmit: (values: ProductFormValues) => Promise<void>;
}

const DEFAULT_IMAGES: Record<PackageModelType, string> = {
  cookie_packet: '/product-images/cocoa-creme-front.svg',
  silver_can: '/product-images/silver-can-front.svg',
  amber_jar: '/product-images/amber-jar-front.svg',
  rice_pouch: '/product-images/basmati-pouch-front.svg',
};

export const ProductFormModal: React.FC<ProductFormModalProps> = ({
  open,
  onClose,
  initialProduct,
  onSubmit,
}) => {
  const fileRef = useRef<HTMLInputElement>(null);

  const [values, setValues] = useState<ProductFormValues>({
    name: '',
    brand: '',
    category: 'Biscuits & Confectionery',
    manufacturer: '',
    manufacturer_address: '',
    batch_number: '',
    quantity: 25,
    net_quantity_declared: '',
    mrp: '',
    manufacturing_date: '',
    expiry_date: '',
    fssai_license: '',
    model_type: 'cookie_packet',
    front_image_url: DEFAULT_IMAGES.cookie_packet,
    imageFile: null,
  });

  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (initialProduct) {
      setValues({
        name: initialProduct.name,
        brand: initialProduct.brand,
        category: initialProduct.category,
        manufacturer: initialProduct.manufacturer,
        manufacturer_address: initialProduct.manufacturer_address || '',
        batch_number: initialProduct.batch_number,
        quantity: initialProduct.quantity,
        net_quantity_declared: initialProduct.net_quantity_declared || '',
        mrp: initialProduct.mrp || '',
        manufacturing_date: initialProduct.manufacturing_date,
        expiry_date: initialProduct.expiry_date,
        fssai_license: initialProduct.fssai_license || '',
        model_type: initialProduct.model_type,
        front_image_url: initialProduct.front_image_url,
        imageFile: null,
      });
    } else {
      setValues({
        name: '',
        brand: '',
        category: 'Biscuits & Confectionery',
        manufacturer: '',
        manufacturer_address: '',
        batch_number: '',
        quantity: 25,
        net_quantity_declared: '',
        mrp: '',
        manufacturing_date: new Date().toISOString().slice(0, 10),
        expiry_date: '',
        fssai_license: '',
        model_type: 'cookie_packet',
        front_image_url: DEFAULT_IMAGES.cookie_packet,
        imageFile: null,
      });
    }
    setErrors({});
  }, [initialProduct, open]);

  const validate = () => {
    const next: Record<string, string> = {};
    if (!values.name.trim()) next.name = 'Product name is required.';
    if (!values.brand.trim()) next.brand = 'Brand name is required.';
    if (!values.manufacturer.trim()) next.manufacturer = 'Manufacturer is required.';
    if (!values.batch_number.trim()) next.batch_number = 'Batch number is required.';
    if (values.quantity < 0) next.quantity = 'Quantity must be 0 or greater.';
    if (!values.manufacturing_date) next.manufacturing_date = 'Manufacturing date is required.';
    if (!values.expiry_date) next.expiry_date = 'Expiry date is required.';
    if (
      values.manufacturing_date &&
      values.expiry_date &&
      values.expiry_date < values.manufacturing_date
    ) {
      next.expiry_date = 'Expiry date cannot precede manufacturing date.';
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleFileChange = (file?: File) => {
    if (!file) return;
    const preview = URL.createObjectURL(file);
    setValues((v) => ({ ...v, front_image_url: preview, imageFile: file }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      await onSubmit(values);
      onClose();
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={initialProduct ? 'Edit Product Details' : 'Add Packaged Product'}
      subtitle="Maintain accurate shelf-life, batch, and manufacturer declarations."
      maxWidth="lg"
    >
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Input
            label="Product Name *"
            value={values.name}
            onChange={(e) => setValues((v) => ({ ...v, name: e.target.value }))}
            error={errors.name}
            placeholder="e.g. Cocoa Crème Cookies"
          />
          <Input
            label="Brand *"
            value={values.brand}
            onChange={(e) => setValues((v) => ({ ...v, brand: e.target.value }))}
            error={errors.brand}
            placeholder="e.g. Artisan Bakery"
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Select
            label="Category"
            value={values.category}
            onChange={(e) => setValues((v) => ({ ...v, category: e.target.value }))}
            options={[
              { value: 'Biscuits & Confectionery', label: 'Biscuits & Confectionery' },
              { value: 'Canned & Preserved Foods', label: 'Canned & Preserved Foods' },
              { value: 'Honey & Natural Sweeteners', label: 'Honey & Natural Sweeteners' },
              { value: 'Grains & Staples', label: 'Grains & Staples' },
              { value: 'Nuts & Dry Fruits', label: 'Nuts & Dry Fruits' },
              { value: 'Beverages & Tea', label: 'Beverages & Tea' },
            ]}
          />
          <Select
            label="Package Form (3D Model)"
            value={values.model_type}
            onChange={(e) => {
              const mt = e.target.value as PackageModelType;
              setValues((v) => ({
                ...v,
                model_type: mt,
                front_image_url: v.imageFile ? v.front_image_url : DEFAULT_IMAGES[mt],
              }));
            }}
            options={[
              { value: 'cookie_packet', label: 'Foil Cookie / Snack Packet' },
              { value: 'silver_can', label: 'Metallic Food Can' },
              { value: 'amber_jar', label: 'Amber Glass Jar' },
              { value: 'rice_pouch', label: 'Stand-up Grain Pouch' },
            ]}
          />
          <Input
            label="Stock Quantity *"
            type="number"
            min={0}
            value={values.quantity}
            onChange={(e) =>
              setValues((v) => ({ ...v, quantity: Number(e.target.value) }))
            }
            error={errors.quantity}
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Input
            label="Manufacturer *"
            value={values.manufacturer}
            onChange={(e) =>
              setValues((v) => ({ ...v, manufacturer: e.target.value }))
            }
            error={errors.manufacturer}
          />
          <Input
            label="Batch Number *"
            value={values.batch_number}
            onChange={(e) =>
              setValues((v) => ({ ...v, batch_number: e.target.value }))
            }
            error={errors.batch_number}
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <Input
            label="Net Quantity"
            placeholder="e.g. 250 g"
            value={values.net_quantity_declared}
            onChange={(e) =>
              setValues((v) => ({ ...v, net_quantity_declared: e.target.value }))
            }
          />
          <Input
            label="MRP"
            placeholder="e.g. ₹120.00"
            value={values.mrp}
            onChange={(e) => setValues((v) => ({ ...v, mrp: e.target.value }))}
          />
          <Input
            label="FSSAI Licence No."
            placeholder="14-digit licence"
            value={values.fssai_license}
            onChange={(e) =>
              setValues((v) => ({ ...v, fssai_license: e.target.value }))
            }
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <Input
            label="Manufacturing Date *"
            type="date"
            value={values.manufacturing_date}
            onChange={(e) =>
              setValues((v) => ({ ...v, manufacturing_date: e.target.value }))
            }
            error={errors.manufacturing_date}
          />
          <Input
            label="Expiry / Best Before Date *"
            type="date"
            value={values.expiry_date}
            onChange={(e) =>
              setValues((v) => ({ ...v, expiry_date: e.target.value }))
            }
            error={errors.expiry_date}
          />
        </div>

        {/* Product Image Upload + Preview */}
        <div className="rounded-md border border-sand bg-ivory/60 p-3.5">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-mahogany">
            Product Image
          </p>
          <div className="flex flex-wrap items-center gap-4">
            <img
              src={values.front_image_url}
              alt="Product preview"
              className="h-20 w-20 rounded border border-sand bg-cream object-contain p-1"
            />
            <div className="space-y-1.5">
              <Button
                type="button"
                size="sm"
                variant="secondary"
                leftIcon={<UploadCloud className="h-3.5 w-3.5" />}
                onClick={() => fileRef.current?.click()}
              >
                Upload Custom Image
              </Button>
              <p className="text-[11px] text-charcoal/70">
                PNG, JPG, WEBP or SVG. Uses selected package studio asset if none uploaded.
              </p>
              <input
                ref={fileRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => handleFileChange(e.target.files?.[0])}
              />
            </div>
          </div>
        </div>

        <div className="flex justify-end gap-2.5 border-t border-sand pt-4">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            {initialProduct ? 'Save Changes' : 'Save Product'}
          </Button>
        </div>
      </form>
    </Modal>
  );
};
