import React from 'react';
import { Search, X } from 'lucide-react';

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  hint?: string;
  rightAdornment?: React.ReactNode;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, hint, rightAdornment, id, className = '', ...rest }, ref) => {
    const inputId = id || rest.name;
    return (
      <div className="w-full">
        {label && (
          <label
            htmlFor={inputId}
            className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-mahogany"
          >
            {label}
          </label>
        )}
        <div className="relative">
          <input
            ref={ref}
            id={inputId}
            className={`h-10 w-full rounded border bg-cream px-3 text-sm text-charcoal placeholder:text-charcoal/45 transition-colors focus:border-burntOrange focus:outline-none focus:ring-2 focus:ring-burntOrange/20 disabled:bg-vanilla/60 disabled:cursor-not-allowed ${
              error ? 'border-status-violation' : 'border-mutedBeige'
            } ${rightAdornment ? 'pr-10' : ''} ${className}`}
            {...rest}
          />
          {rightAdornment && (
            <div className="absolute inset-y-0 right-2 flex items-center">
              {rightAdornment}
            </div>
          )}
        </div>
        {error && <p className="mt-1 text-xs text-status-violation">{error}</p>}
        {!error && hint && <p className="mt-1 text-xs text-charcoal/65">{hint}</p>}
      </div>
    );
  }
);
Input.displayName = 'Input';

interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  error?: string;
  options: Array<{ value: string; label: string }>;
}

export const Select: React.FC<SelectProps> = ({
  label,
  error,
  options,
  id,
  className = '',
  ...rest
}) => {
  const selectId = id || rest.name;
  return (
    <div className="w-full">
      {label && (
        <label
          htmlFor={selectId}
          className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-mahogany"
        >
          {label}
        </label>
      )}
      <select
        id={selectId}
        className={`h-10 w-full rounded border bg-cream px-3 text-sm text-charcoal transition-colors focus:border-burntOrange focus:outline-none focus:ring-2 focus:ring-burntOrange/20 ${
          error ? 'border-status-violation' : 'border-mutedBeige'
        } ${className}`}
        {...rest}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {error && <p className="mt-1 text-xs text-status-violation">{error}</p>}
    </div>
  );
};

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
}

export const SearchBar: React.FC<SearchBarProps> = ({
  value,
  onChange,
  placeholder = 'Search...',
  className = '',
}) => {
  return (
    <div className={`relative ${className}`}>
      <Search
        className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mahogany/60"
        aria-hidden="true"
      />
      <input
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        aria-label={placeholder}
        className="h-10 w-full rounded border border-mutedBeige bg-cream pl-9 pr-8 text-sm text-charcoal placeholder:text-charcoal/45 focus:border-burntOrange focus:outline-none focus:ring-2 focus:ring-burntOrange/20"
      />
      {value && (
        <button
          type="button"
          onClick={() => onChange('')}
          aria-label="Clear search"
          className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-mahogany/60 hover:bg-vanilla hover:text-mahogany"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      )}
    </div>
  );
};
