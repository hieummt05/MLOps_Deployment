'use client';
import { clsx } from 'clsx';
import { ReactNode } from 'react';

export interface SectionHeaderProps {
  icon?: ReactNode;
  title: string;
  subtitle?: string;
  action?: ReactNode;
  variant?: 'default' | 'dark';
  className?: string;
}

export default function SectionHeader({
  icon,
  title,
  subtitle,
  action,
  variant = 'default',
  className,
}: SectionHeaderProps) {
  return (
    <div className={clsx('flex items-center justify-between mb-6', className)}>
      <div className="flex items-center gap-3">
        {icon && (
          <div className={clsx(
            'flex-shrink-0',
            variant === 'default' ? 'text-brand' : 'text-brand/80'
          )}>
            {icon}
          </div>
        )}
        <div>
          <h3 className={clsx(
            'text-xs font-bold uppercase tracking-wider',
            variant === 'default' ? 'text-slate-400' : 'text-white/60'
          )}>
            {title}
          </h3>
          {subtitle && (
            <p className={clsx(
              'text-sm mt-0.5',
              variant === 'default' ? 'text-slate-500' : 'text-white/40'
            )}>
              {subtitle}
            </p>
          )}
        </div>
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}
