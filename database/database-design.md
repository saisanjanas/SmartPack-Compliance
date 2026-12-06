# SmartPack Compliance – Database Design

## 1. Project Overview

SmartPack Compliance uses Supabase PostgreSQL as its cloud database.

The database stores:
- User profiles and roles
- Food product information
- Uploaded packet image metadata
- Indian regulatory rules
- Compliance inspections
- Inspection results
- User activity and audit logs

The original packet images are stored separately in a private Supabase Storage bucket named `product-images`.

## 2. Technology Used

| Technology | Purpose |
|---|---|
| Supabase | Cloud backend platform |
| PostgreSQL | Relational database |
| SQL | Database queries and table creation |
| Supabase Auth | User authentication |
| Supabase Storage | Packet image storage |
| Row Level Security | Database access control |

## 3. Database Tables

The database contains seven core tables.

### 3.1 profiles

Stores registered user information.

| Column | Description |
|---|---|
| id | User ID linked to Supabase Auth |
| full_name | User's name |
| email | Email address |
| role | User role |
| created_at | Account creation time |
| updated_at | Last update time |

Supported roles:
- customs_officer
- shopkeeper
- admin

Default role: shopkeeper.

### 3.2 products

Stores food product information extracted from packet labels.

Important fields:
- Product name and brand
- Product category
- Manufacturer, packer and marketer
- Batch number
- Manufacture date
- Packing date
- Expiry date
- Best-before information
- MRP and net quantity
- Ingredients and nutrition information
- Allergens
- FSSAI licence number
- Country of origin
- Dataset source information

Unknown or unreadable information should remain NULL.

### 3.3 product_images

Stores metadata about packet images.

Important fields:
- Product ID
- Storage path
- Original filename
- Image type (front, back or other)
- MIME type
- File size
- Dataset source
- Uploaded by
- Upload date

Image files are stored in Supabase Storage, not directly inside PostgreSQL.

### 3.4 legal_rules

Stores verified regulatory requirements.

Important fields:
- Rule code
- Rule title
- Description
- Product category
- Field to check
- Legal source
- Source URL
- Effective dates
- Severity
- Validation configuration
- Active status

Only verified legal requirements should be inserted. Rules must preserve their official sources and effective dates.

### 3.5 inspections

Stores every compliance inspection.

Important fields:
- Product ID
- Inspecting user
- Processing status
- Compliance status
- Raw OCR text
- Extracted data
- OCR confidence
- Start time
- Completion time

Possible processing statuses:
- pending
- processing
- completed
- failed

Possible compliance statuses:
- compliant
- non_compliant
- needs_review

### 3.6 inspection_results

Stores individual findings from an inspection.

Important fields:
- Inspection ID
- Legal rule ID
- Field checked
- Extracted value
- Expected value
- Result
- Explanation
- Evidence
- Confidence

Possible results:
- pass
- fail
- warning
- not_found
- needs_review

### 3.7 audit_logs

Stores important user activities.

Examples:
- Product uploads
- Compliance inspections
- Report generation
- Important account activities
- Other recorded actions

Important fields:
- User ID
- Action
- Entity type
- Entity ID
- Additional details
- IP address
- Creation time

## 4. Database Relationships

The database currently has eight foreign-key relationships.

| Child table | Foreign key | Parent table |
|---|---|---|
| products | created_by | profiles |
| product_images | product_id | products |
| product_images | uploaded_by | profiles |
| inspections | product_id | products |
| inspections | inspected_by | profiles |
| inspection_results | inspection_id | inspections |
| inspection_results | legal_rule_id | legal_rules |
| audit_logs | user_id | profiles |

### Relationship overview

- One profile can create multiple products.
- One product can have multiple images.
- One product can have multiple inspections.
- One inspection can have multiple results.
- One legal rule can be referenced by multiple results.
- One profile can have multiple audit log entries.

## 5. Database Indexes

Indexes were created to improve searching and filtering.

They cover:
- Product name
- Brand
- Batch number
- Product image relationships
- Inspection relationships
- Inspection status and creation date
- Legal rule category and active status
- Audit log user and creation date


## 6. Security and Row Level Security

RLS is enabled on all seven public tables.

A role-checking function is available:

`public.get_user_role()`

It returns the role of the currently authenticated user.

### Current access policies

| Table | SELECT | INSERT | UPDATE |
|---|---|---|---|
| profiles | Own profile / Admin | Own shopkeeper profile | Not configured |
| products | Own products / Officer / Admin | Own products for all three roles | Own products / Officer / Admin |
| product_images | Own product images / Officer / Admin | Own product or Officer/Admin access; uploader must be the current user | Not configured |
| legal_rules | All authenticated users | Admin only | Admin only |
| inspections | Own inspections / Own products / Officer / Admin | Officer / Admin; inspector must be current user | Officer can update own inspections; Admin can update any inspection |
| inspection_results | Results for own inspections / Own products / Officer / Admin | Officer can insert results for own inspections; Admin can insert results for any inspection | Not configured |
| audit_logs | Own logs / Admin | Own logs | Not configured |

There are currently 17 database policies across the seven tables.

No general DELETE policies have been configured.

### Important security notes

- Users must not be allowed to change their own roles.
- Admin and Customs Officer roles must be assigned through a trusted administrative process.
- The private Storage bucket must not be made public.
- The backend must keep Supabase secret credentials server-side.
- The Supabase secret/service-role key must never be exposed to the frontend.
- Storage access and backend authentication still require end-to-end security testing.
- Profile creation during registration must be implemented and tested.



## 7. Image Storage

Storage bucket:

`product-images`

Configuration:
- Private bucket
- Public access disabled
- Original image files stored in Supabase Storage
- Image metadata stored in `product_images`

The broad authenticated-client upload policy was removed.

The intended architecture is for FastAPI to handle image uploads and retrieval using server-side Supabase credentials.

## 8. Data Handling Guidelines

- Use genuine food product data from verified sources.
- Preserve dataset provenance.
- Do not create fabricated product records.
- Keep unavailable fields as NULL.
- Do not confuse manufacture date, packing date, expiry date and best-before information.
- Store OCR output separately from the original image.
- Do not treat missing or unreadable information as automatic proof of non-compliance.

## 9. Project Folder Structure

```text
SmartPack-Compliance/
│
├── backend/
│   └── app/
│       ├── auth/
│       ├── database/
│       ├── routes/
│       └── services/
│
├── database/
│   ├── schema.sql
│   └── database-design.md
│
├── dataset/
│
├── .gitignore
└── README.md
```


## 10. Remaining Database Work

The following tasks must be completed before considering the database fully tested:

1. Implement automatic profile creation during user registration.
2. Configure trusted assignment of Customs Officer and Admin roles.
3. Test authentication using separate accounts for all three roles.
4. Test database access restrictions using those accounts.
5. Verify backend-only Storage upload and download.
6. Test database operations through FastAPI.
7. Review and improve policies before production deployment.


## 11. Database Completion Summary

| Component | Current status |
|---|---|
| Seven database tables | Created |
| Eight foreign-key relationships | Verified |
| Fifteen database indexes | Created |
| RLS enabled on all seven tables | Verified |
| Role-checking function | Created |
| Seventeen RLS policies | Verified |
| Private Storage bucket | Configured |
| SQL schema documentation | Updated |
| Database design documentation | Updated |
| Authentication testing | Pending |
| Role-based access testing | Pending |
| Storage integration testing | Pending |
| FastAPI database integration testing | Pending |

---

**Project:** SmartPack Compliance
**Database:** Supabase PostgreSQL
**Backend:** Python FastAPI
**Storage:** Supabase Storage
**Purpose:** Indian packaged food label compliance checking.


---

**Project:** SmartPack Compliance
**Database:** Supabase PostgreSQL
**Backend:** Python FastAPI
**Storage:** Supabase Storage
**Purpose:** Indian packaged food label compliance checking.
