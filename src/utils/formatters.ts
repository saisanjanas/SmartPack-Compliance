import { format, differenceInCalendarDays, parseISO, isValid } from 'date-fns';
import type { ComplianceStatus, ExpiryBucket, UserRole } from '../types';

export function formatDisplayDate(dateStr?: string | null): string {
  if (!dateStr) return '—';
  const parsed = parseISO(dateStr);
  if (!isValid(parsed)) return dateStr;
  return format(parsed, 'dd MMM yyyy');
}

export function formatDateTime(dateStr?: string | null): string {
  if (!dateStr) return '—';
  const parsed = parseISO(dateStr);
  if (!isValid(parsed)) return dateStr;
  return format(parsed, 'dd MMM yyyy, HH:mm');
}

export function getDaysRemaining(expiryDateStr: string): number {
  const parsed = parseISO(expiryDateStr);
  if (!isValid(parsed)) return 0;
  return differenceInCalendarDays(parsed, new Date());
}

export function getExpiryBucket(daysRemaining: number): ExpiryBucket {
  if (daysRemaining < 0) return 'expired';
  if (daysRemaining <= 7) return 'within_7_days';
  if (daysRemaining <= 30) return 'within_30_days';
  return 'safe';
}

export function formatComplianceLabel(status: ComplianceStatus): string {
  switch (status) {
    case 'compliant':
      return 'Compliant';
    case 'non_compliant':
      return 'Non-Compliant';
    case 'review_required':
      return 'Review Required';
    case 'pending':
      return 'Pending Inspection';
  }
}

export function formatRoleLabel(role: UserRole): string {
  switch (role) {
    case 'officer':
      return 'Customs Officer';
    case 'shopkeeper':
      return 'Shopkeeper';
    case 'admin':
      return 'Administrator';
  }
}

export function formatExpiryBucketLabel(bucket: ExpiryBucket): string {
  switch (bucket) {
    case 'expired':
      return 'Expired';
    case 'within_7_days':
      return 'Expiring ≤ 7 Days';
    case 'within_30_days':
      return 'Expiring ≤ 30 Days';
    case 'safe':
      return 'Safe Inventory';
  }
}
