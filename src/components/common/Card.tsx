import React from 'react';

interface CardProps {
  children: React.ReactNode;
  className?: string;
  padding?: 'none' | 'sm' | 'md' | 'lg';
}

const PADDING = {
  none: '',
  sm: 'p-4',
  md: 'p-5',
  lg: 'p-6',
};

export const Card: React.FC<CardProps> = ({
  children,
  className = '',
  padding = 'md',
}) => {
  return (
    <div
      className={`bg-cream border border-sand rounded-md shadow-card ${PADDING[padding]} ${className}`}
    >
      {children}
    </div>
  );
};

interface StatCardProps {
  label: string;
  value: string | number;
  hint?: string;
  icon: React.ReactNode;
  accent?: 'default' | 'compliant' | 'warning' | 'violation';
  onClick?: () => void;
}

export const StatCard: React.FC<StatCardProps> = ({
  label,
  value,
  icon,
  accent = 'default',
  onClick,
}) => {
  const accentRing = {
    default: 'bg-vanilla text-terracotta border-sand',
    compliant: 'bg-status-compliantBg text-status-compliant border-status-compliantBorder',
    warning: 'bg-status-warningBg text-status-warning border-status-warningBorder',
    violation: 'bg-status-violationBg text-status-violation border-status-violationBorder',
  }[accent];

  const Tag = onClick ? 'button' : 'div';

  return (
    <Tag
      type={onClick ? 'button' : undefined}
      onClick={onClick}
      className={`w-full text-left bg-cream border border-sand rounded-md p-5 shadow-card transition-all duration-150 ${
        onClick ? 'hover:border-burntOrange hover:shadow-elevated cursor-pointer' : ''
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-mahogany/80">
            {label}
          </p>
          <p className="mt-2 text-2xl font-bold text-mahogany font-sans tabular-nums">
            {value}
          </p>
          
        </div>
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded border ${accentRing}`}
        >
          {icon}
        </div>
      </div>
    </Tag>
  );
};
