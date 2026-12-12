# SmartPack Compliance

SmartPack Compliance is a web-based system designed to inspect food and packaged commodity labels and support compliance checks under Indian Legal Metrology requirements.

## Project Overview

The system allows users to upload product packaging images, extract label information using OCR and YOLO-based field detection, store product and inspection data, and generate compliance reports.

## Main Modules

- **Frontend:** React, Vite, TypeScript and Tailwind CSS.
- **Backend:** FastAPI and Python.
- **Database and Storage:** Supabase and PostgreSQL.
- **OCR:** PaddleOCR.
- **Object Detection:** Ultralytics YOLO.
- **Reports:** PDF inspection reports.

## User Roles

- **Shopkeeper:** Manage products, upload packaging images and view relevant product inspections.
- **Customs Officer:** Create inspections, review extracted information and record compliance results.
- **Admin:** Manage administrative operations and legal-rule data.

## Backend Documentation

Refer to [API_HANDOVER.md](API_HANDOVER.md) for:

- Backend setup and configuration.
- Database schema and access policies.
- API endpoints and request formats.
- Authentication and authorization.
- OCR and YOLO processing workflow.
- Product extraction output.
- PDF report generation.
- Frontend integration instructions.
- Deployment considerations and known limitations.

## Important Notes

- Configure environment variables using the relevant `.env.example` file.
- Never commit actual `.env` files, API keys or service-role secrets.
- OCR and object-detection results require human verification before final compliance decisions.
- The YOLO detection model currently has experimental accuracy and should not be treated as production-grade.

## Development

Each project member maintains their assigned feature branch. Integration should be performed after the individual modules and their handover documentation are ready.
