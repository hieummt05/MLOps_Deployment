'use client';
import { clsx } from 'clsx';
import { Minus,TrendingDown,TrendingUp } from 'lucide-react';
import { HTMLAttributes,forwardRef } from 'react';

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'positive' | 'negative' | 'neutral' | 'info' | 'warning' | 'brand' | 'default';
  size?: 'sm' | 'md';
  showIcon?: boolean;
}

const Badge = forwardRef<HTMLSpanElement, BadgeProps>(
  ({ className, variant = 'default', size = 'sm', showIcon = false, children, ...props }, ref) => {
    const variants = {
      positive: 'bg-emerald-50 text-emerald-600 border-emerald-100',
      negative: 'bg-coral-50 text-coral-600 border-coral-100',
      neutral: 'bg-indigo-50 text-indigo-600 border-indigo-100',
      info: 'bg-blue-50 text-blue-600 border-blue-100',
      warning: 'bg-amber-50 text-amber-600 border-amber-100',
      brand: 'bg-brand/10 text-brand border-brand/20',
      default: 'bg-slate-50 text-slate-600 border-slate-100',
    };

    const sizes = {
      sm: 'text-[11px] px-2.5 py-0.5',
      md: 'text-xs px-3 py-1',
    };

    const icons = {
      positive: <TrendingUp className="w-3 h-3" />,
      negative: <TrendingDown className="w-3 h-3" />,
      neutral: <Minus className="w-3 h-3" />,
    };

    return (
      <span
        ref={ref}
        className={clsx(
          'inline-flex items-center gap-1.5 font-bold uppercase tracking-wider border rounded-full',
          variants[variant],
          sizes[size],
          className,
        )}
        {...props}
      >
        {showIcon && variant in icons && icons[variant as keyof typeof icons]}
        {children}
      </span>
    );
  }
);

Badge.displayName = 'Badge';
export default Badge;
