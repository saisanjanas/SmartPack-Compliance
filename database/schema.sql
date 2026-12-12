
-- ============================================
-- SMARTPACK COMPLIANCE
-- DATABASE SCHEMA
-- PostgreSQL / Supabase
-- ============================================

-- 1. PROFILES
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT,
    email TEXT UNIQUE,
    role TEXT NOT NULL DEFAULT 'shopkeeper'
        CHECK (role IN ('customs_officer', 'shopkeeper', 'admin')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. PRODUCTS
CREATE TABLE IF NOT EXISTS public.products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_name TEXT,
    brand TEXT,
    category TEXT,
    manufacturer TEXT,
    packer TEXT,
    marketer TEXT,
    batch_number TEXT,
    manufacture_date DATE,
    packing_date DATE,
    expiry_date DATE,
    best_before TEXT,
    mrp NUMERIC(10,2),
    net_quantity TEXT,
    ingredients TEXT,
    nutrition_info JSONB,
    allergens TEXT,
    fssai_license_no TEXT,
    country_of_origin TEXT,
    source_dataset TEXT,
    source_record_id TEXT,
    created_by UUID REFERENCES public.profiles(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. PRODUCT IMAGES
CREATE TABLE IF NOT EXISTS public.product_images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES public.products(id)
        ON DELETE CASCADE,
    storage_path TEXT NOT NULL,
    original_filename TEXT,
    image_type TEXT CHECK (
        image_type IN ('front', 'back', 'other')
    ),
    mime_type TEXT,
    file_size BIGINT,
    source_dataset TEXT,
    source_image_id TEXT,
    uploaded_by UUID REFERENCES public.profiles(id),
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. LEGAL RULES
CREATE TABLE IF NOT EXISTS public.legal_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_code TEXT NOT NULL,
    rule_title TEXT NOT NULL,
    description TEXT,
    product_category TEXT,
    field_to_check TEXT NOT NULL,
    legal_source TEXT,
    source_url TEXT,
    effective_from DATE,
    effective_until DATE,
    severity TEXT CHECK (
        severity IN ('critical', 'major', 'minor')
    ),
    validation_config JSONB,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (rule_code, effective_from)
);

-- 5. INSPECTIONS
CREATE TABLE IF NOT EXISTS public.inspections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES public.products(id),
    inspected_by UUID REFERENCES public.profiles(id),
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    compliance_status TEXT CHECK (
        compliance_status IN (
            'compliant', 'non_compliant', 'needs_review'
        )
    ),
    raw_ocr_text TEXT,
    extracted_data JSONB,
    ocr_confidence NUMERIC(5,2),
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. INSPECTION RESULTS
CREATE TABLE IF NOT EXISTS public.inspection_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    inspection_id UUID NOT NULL
        REFERENCES public.inspections(id) ON DELETE CASCADE,
    legal_rule_id UUID REFERENCES public.legal_rules(id),
    field_checked TEXT NOT NULL,
    extracted_value TEXT,
    expected_value TEXT,
    result TEXT NOT NULL CHECK (
        result IN ('pass', 'fail', 'warning', 'not_found', 'needs_review')
    ),
    explanation TEXT,
    evidence TEXT,
    confidence NUMERIC(5,2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. AUDIT LOGS
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.profiles(id),
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id UUID,
    details JSONB,
    ip_address INET,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================
-- DATABASE INDEXES
-- ============================================

CREATE INDEX IF NOT EXISTS idx_products_name
ON public.products(product_name);

CREATE INDEX IF NOT EXISTS idx_products_brand
ON public.products(brand);

CREATE INDEX IF NOT EXISTS idx_products_batch
ON public.products(batch_number);

CREATE INDEX IF NOT EXISTS idx_product_images_product
ON public.product_images(product_id);

CREATE INDEX IF NOT EXISTS idx_product_images_uploaded_by
ON public.product_images(uploaded_by);

CREATE INDEX IF NOT EXISTS idx_inspections_product
ON public.inspections(product_id);

CREATE INDEX IF NOT EXISTS idx_inspections_inspected_by
ON public.inspections(inspected_by);

CREATE INDEX IF NOT EXISTS idx_inspections_status
ON public.inspections(status);

CREATE INDEX IF NOT EXISTS idx_inspections_created_at
ON public.inspections(created_at);

CREATE INDEX IF NOT EXISTS idx_results_inspection
ON public.inspection_results(inspection_id);

CREATE INDEX IF NOT EXISTS idx_results_legal_rule
ON public.inspection_results(legal_rule_id);

CREATE INDEX IF NOT EXISTS idx_legal_rules_active
ON public.legal_rules(is_active);

CREATE INDEX IF NOT EXISTS idx_legal_rules_category
ON public.legal_rules(product_category);

CREATE INDEX IF NOT EXISTS idx_audit_logs_user
ON public.audit_logs(user_id);

CREATE INDEX IF NOT EXISTS idx_audit_logs_created
ON public.audit_logs(created_at);

-- ============================================
-- ROLE CHECKING FUNCTION
-- ============================================

CREATE OR REPLACE FUNCTION public.get_user_role()
RETURNS TEXT
LANGUAGE SQL
SECURITY DEFINER
SET search_path = ''
STABLE
AS $$
    SELECT role
    FROM public.profiles
    WHERE id = (SELECT auth.uid())
    LIMIT 1;
$$;

GRANT EXECUTE ON FUNCTION public.get_user_role()
TO authenticated;

-- ============================================
-- AUTOMATIC PROFILE CREATION
-- ============================================

CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
    INSERT INTO public.profiles (
        id,
        full_name,
        email,
        role
    )
    VALUES (
        NEW.id,
        NEW.raw_user_meta_data ->> 'full_name',
        NEW.email,
        'shopkeeper'
    );

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created
ON auth.users;

CREATE TRIGGER on_auth_user_created
AFTER INSERT ON auth.users
FOR EACH ROW
EXECUTE FUNCTION public.handle_new_user();

-- ============================================
-- ENABLE ROW LEVEL SECURITY
-- ============================================

ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.products ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.product_images ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.legal_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inspections ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.inspection_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- ============================================
-- PROFILES POLICIES
-- ============================================

DROP POLICY IF EXISTS "Users can view own profile"
ON public.profiles;

CREATE POLICY "Users can view own profile"
ON public.profiles
FOR SELECT TO authenticated
USING (
    id = (SELECT auth.uid())
    OR (SELECT public.get_user_role()) = 'admin'
);

DROP POLICY IF EXISTS "Users can create own shopkeeper profile"
ON public.profiles;

CREATE POLICY "Users can create own shopkeeper profile"
ON public.profiles
FOR INSERT TO authenticated
WITH CHECK (
    id = (SELECT auth.uid())
    AND role = 'shopkeeper'
);

-- ============================================
-- PRODUCTS POLICIES
-- ============================================

DROP POLICY IF EXISTS "View products by role"
ON public.products;

CREATE POLICY "View products by role"
ON public.products
FOR SELECT TO authenticated
USING (
    created_by = (SELECT auth.uid())
    OR (SELECT public.get_user_role())
       IN ('customs_officer', 'admin')
);

DROP POLICY IF EXISTS "Users can create products"
ON public.products;

CREATE POLICY "Users can create products"
ON public.products
FOR INSERT TO authenticated
WITH CHECK (
    created_by = (SELECT auth.uid())
    AND (SELECT public.get_user_role())
        IN ('shopkeeper', 'customs_officer', 'admin')
);

DROP POLICY IF EXISTS "Update products by role"
ON public.products;

CREATE POLICY "Update products by role"
ON public.products
FOR UPDATE TO authenticated
USING (
    created_by = (SELECT auth.uid())
    OR (SELECT public.get_user_role())
       IN ('customs_officer', 'admin')
)
WITH CHECK (
    created_by = (SELECT auth.uid())
    OR (SELECT public.get_user_role())
       IN ('customs_officer', 'admin')
);

-- ============================================
-- PRODUCT IMAGES POLICIES
-- ============================================

DROP POLICY IF EXISTS "View product images by role"
ON public.product_images;

CREATE POLICY "View product images by role"
ON public.product_images
FOR SELECT TO authenticated
USING (
    EXISTS (
        SELECT 1
        FROM public.products p
        WHERE p.id = product_images.product_id
        AND (
            p.created_by = (SELECT auth.uid())
            OR (SELECT public.get_user_role())
               IN ('customs_officer', 'admin')
        )
    )
);

DROP POLICY IF EXISTS "Upload product images by role"
ON public.product_images;

CREATE POLICY "Upload product images by role"
ON public.product_images
FOR INSERT TO authenticated
WITH CHECK (
    uploaded_by = (SELECT auth.uid())
    AND EXISTS (
        SELECT 1
        FROM public.products p
        WHERE p.id = product_images.product_id
        AND (
            p.created_by = (SELECT auth.uid())
            OR (SELECT public.get_user_role())
               IN ('customs_officer', 'admin')
        )
    )
);

-- ============================================
-- LEGAL RULES POLICIES
-- ============================================

DROP POLICY IF EXISTS "Authenticated users can view legal rules"
ON public.legal_rules;

CREATE POLICY "Authenticated users can view legal rules"
ON public.legal_rules
FOR SELECT TO authenticated
USING (true);

DROP POLICY IF EXISTS "Admins can insert legal rules"
ON public.legal_rules;

CREATE POLICY "Admins can insert legal rules"
ON public.legal_rules
FOR INSERT TO authenticated
WITH CHECK (
    (SELECT public.get_user_role()) = 'admin'
);

DROP POLICY IF EXISTS "Admins can update legal rules"
ON public.legal_rules;

CREATE POLICY "Admins can update legal rules"
ON public.legal_rules
FOR UPDATE TO authenticated
USING (
    (SELECT public.get_user_role()) = 'admin'
)
WITH CHECK (
    (SELECT public.get_user_role()) = 'admin'
);

-- ============================================
-- INSPECTIONS POLICIES
-- ============================================

DROP POLICY IF EXISTS "View inspections by role"
ON public.inspections;

CREATE POLICY "View inspections by role"
ON public.inspections
FOR SELECT TO authenticated
USING (
    inspected_by = (SELECT auth.uid())
    OR EXISTS (
        SELECT 1
        FROM public.products p
        WHERE p.id = inspections.product_id
        AND p.created_by = (SELECT auth.uid())
    )
    OR (SELECT public.get_user_role())
       IN ('customs_officer', 'admin')
);

DROP POLICY IF EXISTS "Officers and admins can create inspections"
ON public.inspections;

CREATE POLICY "Officers and admins can create inspections"
ON public.inspections
FOR INSERT TO authenticated
WITH CHECK (
    inspected_by = (SELECT auth.uid())
    AND (SELECT public.get_user_role())
        IN ('customs_officer', 'admin')
);

DROP POLICY IF EXISTS "Officers and admins can update inspections"
ON public.inspections;

CREATE POLICY "Officers and admins can update inspections"
ON public.inspections
FOR UPDATE TO authenticated
USING (
    (
        inspected_by = (SELECT auth.uid())
        AND (SELECT public.get_user_role()) = 'customs_officer'
    )
    OR (SELECT public.get_user_role()) = 'admin'
)
WITH CHECK (
    (
        inspected_by = (SELECT auth.uid())
        AND (SELECT public.get_user_role()) = 'customs_officer'
    )
    OR (SELECT public.get_user_role()) = 'admin'
);

-- ============================================
-- INSPECTION RESULTS POLICIES
-- ============================================

DROP POLICY IF EXISTS "View inspection results by role"
ON public.inspection_results;

CREATE POLICY "View inspection results by role"
ON public.inspection_results
FOR SELECT TO authenticated
USING (
    EXISTS (
        SELECT 1
        FROM public.inspections i
        WHERE i.id = inspection_results.inspection_id
        AND (
            i.inspected_by = (SELECT auth.uid())
            OR EXISTS (
                SELECT 1
                FROM public.products p
                WHERE p.id = i.product_id
                AND p.created_by = (SELECT auth.uid())
            )
            OR (SELECT public.get_user_role())
               IN ('customs_officer', 'admin')
        )
    )
);

DROP POLICY IF EXISTS "Officers and admins can insert inspection results"
ON public.inspection_results;

CREATE POLICY "Officers and admins can insert inspection results"
ON public.inspection_results
FOR INSERT TO authenticated
WITH CHECK (
    EXISTS (
        SELECT 1
        FROM public.inspections i
        WHERE i.id = inspection_results.inspection_id
        AND (
            (
                i.inspected_by = (SELECT auth.uid())
                AND (SELECT public.get_user_role()) = 'customs_officer'
            )
            OR (SELECT public.get_user_role()) = 'admin'
        )
    )
);

-- ============================================
-- AUDIT LOG POLICIES
-- ============================================

DROP POLICY IF EXISTS "View audit logs by role"
ON public.audit_logs;

CREATE POLICY "View audit logs by role"
ON public.audit_logs
FOR SELECT TO authenticated
USING (
    user_id = (SELECT auth.uid())
    OR (SELECT public.get_user_role()) = 'admin'
);

DROP POLICY IF EXISTS "Users can create own audit logs"
ON public.audit_logs;

CREATE POLICY "Users can create own audit logs"
ON public.audit_logs
FOR INSERT TO authenticated
WITH CHECK (
    user_id = (SELECT auth.uid())
);

-- ============================================
-- END OF SMARTPACK DATABASE SCHEMA
-- ============================================
s