import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  ShieldAlert,
  XCircle,
} from 'lucide-react';
import type {
  AccountStatus,
  CheckOutcome,
  ComplianceStatus,
  ExpiryBucket,
} from '../../types';
import { formatComplianceLabel, formatExpiryBucketLabel } from '../../utils/formatters';

interface StatusBadgeProps {
  status: ComplianceStatus | CheckOutcome | ExpiryBucket | AccountStatus;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, className = '' }) => {
  const styles: Record<
    string,
    { bg: string; text: string; border: string; icon: React.ReactNode; label: string }
  > = {
    compliant: {
      bg: 'bg-status-compliantBg',
      text: 'text-status-compliant',
      border: 'border-status-compliantBorder',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
      label: formatComplianceLabel('compliant'),
    },
    passed: {
      bg: 'bg-status-compliantBg',
      text: 'text-status-compliant',
      border: 'border-status-compliantBorder',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
      label: 'Passed',
    },
    safe: {
      bg: 'bg-status-compliantBg',
      text: 'text-status-compliant',
      border: 'border-status-compliantBorder',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
      label: formatExpiryBucketLabel('safe'),
    },
    active: {
      bg: 'bg-status-compliantBg',
      text: 'text-status-compliant',
      border: 'border-status-compliantBorder',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
      label: 'Active',
    },
    non_compliant: {
      bg: 'bg-status-violationBg',
      text: 'text-status-violation',
      border: 'border-status-violationBorder',
      icon: <XCircle className="h-3.5 w-3.5" />,
      label: formatComplianceLabel('non_compliant'),
    },
    failed: {
      bg: 'bg-status-violationBg',
      text: 'text-status-violation',
      border: 'border-status-violationBorder',
      icon: <XCircle className="h-3.5 w-3.5" />,
      label: 'Violation',
    },
    missing: {
      bg: 'bg-status-violationBg',
      text: 'text-status-violation',
      border: 'border-status-violationBorder',
      icon: <ShieldAlert className="h-3.5 w-3.5" />,
      label: 'Missing Field',
    },
    expired: {
      bg: 'bg-status-violationBg',
      text: 'text-status-violation',
      border: 'border-status-violationBorder',
      icon: <XCircle className="h-3.5 w-3.5" />,
      label: formatExpiryBucketLabel('expired'),
    },
    suspended: {
      bg: 'bg-status-violationBg',
      text: 'text-status-violation',
      border: 'border-status-violationBorder',
      icon: <XCircle className="h-3.5 w-3.5" />,
      label: 'Suspended',
    },
    review_required: {
      bg: 'bg-status-warningBg',
      text: 'text-status-warning',
      border: 'border-status-warningBorder',
      icon: <AlertTriangle className="h-3.5 w-3.5" />,
      label: formatComplianceLabel('review_required'),
    },
    warning: {
      bg: 'bg-status-warningBg',
      text: 'text-status-warning',
      border: 'border-status-warningBorder',
      icon: <AlertTriangle className="h-3.5 w-3.5" />,
      label: 'Warning',
    },
    ocr_unreadable: {
      bg: 'bg-status-warningBg',
      text: 'text-status-warning',
      border: 'border-status-warningBorder',
      icon: <AlertTriangle className="h-3.5 w-3.5" />,
      label: 'OCR Unclear',
    },
    within_7_days: {
      bg: 'bg-status-warningBg',
      text: 'text-status-warning',
      border: 'border-status-warningBorder',
      icon: <AlertTriangle className="h-3.5 w-3.5" />,
      label: formatExpiryBucketLabel('within_7_days'),
    },
    within_30_days: {
      bg: 'bg-vanilla',
      text: 'text-terracotta',
      border: 'border-mutedBeige',
      icon: <Clock className="h-3.5 w-3.5" />,
      label: formatExpiryBucketLabel('within_30_days'),
    },
    pending: {
      bg: 'bg-vanilla',
      text: 'text-mahogany',
      border: 'border-sand',
      icon: <Clock className="h-3.5 w-3.5" />,
      label: 'Pending',
    },
  };

  const cfg = styles[status] || styles.pending;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded border px-2.5 py-0.5 text-xs font-medium tracking-tight ${cfg.bg} ${cfg.text} ${cfg.border} ${className}`}
    >
      {cfg.icon}
      <span>{cfg.label}</span>
    </span>
  );
};
