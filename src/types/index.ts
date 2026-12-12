export type AppMode = 'demo' | 'live';

export type UserRole = 'officer' | 'shopkeeper' | 'admin';

export type AccountStatus = 'active' | 'pending' | 'suspended';

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  status: AccountStatus;
  department?: string;
  store_name?: string;
  registered_at: string;
  last_login_at?: string;
}

export interface AuthSession {
  access_token: string;
  token_type: string;
  user: User;
  mode: AppMode;
}

export type ComplianceStatus =
  | 'compliant'
  | 'non_compliant'
  | 'review_required'
  | 'pending';

export type PackageModelType =
  | 'cookie_packet'
  | 'silver_can'
  | 'amber_jar'
  | 'rice_pouch';

export type DeclarationFieldKey =
  | 'product_name'
  | 'brand'
  | 'manufacturer'
  | 'manufacturer_address'
  | 'net_quantity'
  | 'mrp'
  | 'batch_number'
  | 'manufacturing_date'
  | 'expiry_date'
  | 'ingredients'
  | 'veg_non_veg'
  | 'fssai_license'
  | 'country_of_origin'
  | 'customer_care';

export interface DeclarationZone {
  field: DeclarationFieldKey;
  label: string;
  value: string | null;
  verified: boolean;
  confidence?: number;
  side: 'front' | 'back';
  /** Normalized 3D or 2D hotspot coordinates */
  anchor3D: [number, number, number];
  hotspot2D: { x: number; y: number };
  issue?: string;
}

export interface Product {
  id: string;
  name: string;
  brand: string;
  category: string;
  manufacturer: string;
  manufacturer_address?: string;
  batch_number: string;
  quantity: number;
  unit?: string;
  net_quantity_declared?: string;
  mrp?: string;
  manufacturing_date: string;
  expiry_date: string;
  compliance_status: ComplianceStatus;
  last_inspection_id?: string;
  last_inspected_at?: string;
  front_image_url: string;
  back_image_url?: string;
  model_type: PackageModelType;
  shopkeeper_id?: string;
  shopkeeper_name?: string;
  fssai_license?: string;
  veg_type?: 'veg' | 'non_veg';
  created_at: string;
  updated_at?: string;
}

export interface ExtractedDeclarations {
  product_name?: string | null;
  brand?: string | null;
  manufacturer?: string | null;
  manufacturer_address?: string | null;
  net_quantity?: string | null;
  mrp?: string | null;
  batch_number?: string | null;
  manufacturing_date?: string | null;
  expiry_date?: string | null;
  ingredients?: string | null;
  veg_non_veg?: string | null;
  fssai_license?: string | null;
  country_of_origin?: string | null;
  customer_care?: string | null;
  raw_ocr_text?: string;
  ocr_confidence?: number;
}

export type CheckOutcome = 'passed' | 'warning' | 'failed' | 'ocr_unreadable' | 'missing';

export interface ComplianceCheckItem {
  id: string;
  field: DeclarationFieldKey | string;
  title: string;
  status: CheckOutcome;
  extracted_value?: string | null;
  expected_requirement: string;
  regulatory_reference?: string;
  severity?: 'low' | 'medium' | 'high' | 'critical';
  explanation?: string;
  evidence_snippet?: string;
}

export interface InspectionRecord {
  id: string;
  product_id?: string;
  product_name: string;
  brand?: string;
  category?: string;
  batch_number?: string;
  officer_id: string;
  officer_name: string;
  shopkeeper_id?: string;
  shopkeeper_name?: string;
  inspected_at: string;
  status: ComplianceStatus;
  compliance_score?: number | null;
  front_image_url: string;
  back_image_url?: string;
  model_type: PackageModelType;
  extracted_data: ExtractedDeclarations;
  checks: ComplianceCheckItem[];
  declaration_zones?: DeclarationZone[];
  ocr_warnings?: string[];
  ai_summary?: string | null;
  source: 'live_api' | 'demo_simulation';
}

export type ExpiryBucket = 'expired' | 'within_7_days' | 'within_30_days' | 'safe';

export interface ExpiryRecord {
  product_id: string;
  product_name: string;
  brand: string;
  category: string;
  batch_number: string;
  quantity: number;
  manufacturing_date: string;
  expiry_date: string;
  days_remaining: number;
  bucket: ExpiryBucket;
  image_url: string;
  compliance_status: ComplianceStatus;
}

export interface RegulatoryRule {
  id: string;
  rule_code: string;
  name: string;
  regulatory_reference: string;
  category: string;
  applicability: string;
  effective_date: string;
  status: 'active' | 'draft' | 'archived';
  description: string;
  mandatory_fields: string[];
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  category: 'inspection' | 'expiry' | 'compliance' | 'system';
  severity: 'info' | 'warning' | 'critical' | 'success';
  read: boolean;
  created_at: string;
  link?: string;
}

export interface AuditLogEntry {
  id: string;
  activity: string;
  user_name: string;
  user_role: UserRole;
  timestamp: string;
  related_entity: string;
  entity_id: string;
  action_details: string;
  source: 'live_api' | 'demo_simulation';
}

export interface ApiServiceError {
  status?: number;
  message: string;
  detail?: string;
  isNetworkError?: boolean;
}
