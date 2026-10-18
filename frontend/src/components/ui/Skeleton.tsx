'use client';
import { clsx } from 'clsx';

export interface SkeletonProps {
  variant?: 'text' | 'card' | 'chart' | 'table-row' | 'circle' | 'rect';
  width?: string;
  height?: string;
  className?: string;
  count?: number;
}

export default function Skeleton({ 
  variant = 'text', 
  width, 
  height, 
  className, 
  count = 1 
}: SkeletonProps) {
  const baseClass = 'animate-pulse bg-slate-200 rounded-lg';

  const variants = {
    text: 'h-4 rounded-md',
    card: 'h-48 rounded-2xl',
    chart: 'h-56 rounded-2xl',
    'table-row': 'h-12 rounded-lg',
    circle: 'rounded-full',
    rect: 'rounded-xl',
  };

  const items = Array.from({ length: count }, (_, i) => i);

  return (
    <div className={clsx('space-y-3', className)}>
      {items.map((i) => (
        <div
          key={i}
          className={clsx(baseClass, variants[variant])}
          style={{
            width: width || (variant === 'text' ? `${75 + Math.random() * 25}%` : '100%'),
            height: height || undefined,
          }}
        />
      ))}
    </div>
  );
}

/* ─── Page Loading Skeleton ─── */
export function PageSkeleton() {
  return (
    <div className="animate-pulse space-y-8 py-6">
      {/* Header */}
      <div className="space-y-3">
        <div className="h-8 bg-slate-200 rounded-lg w-1/3" />
        <div className="h-4 bg-slate-200 rounded-md w-2/3" />
      </div>

      {/* Cards grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-36 bg-slate-200 rounded-2xl" />
        ))}
      </div>

      {/* Chart */}
      <div className="h-64 bg-slate-200 rounded-2xl" />

      {/* Table */}
      <div className="space-y-3">
        <div className="h-10 bg-slate-200 rounded-lg" />
        {[1, 2, 3, 4, 5].map((i) => (
          <div key={i} className="h-14 bg-slate-100 rounded-lg" />
        ))}
      </div>
    </div>
  );
}

/* ─── Inline Loading ─── */
export function LoadingSpinner({ text = 'Loading...', className }: { text?: string; className?: string }) {
  return (
    <div className={clsx('flex flex-col items-center justify-center py-16', className)}>
      <div className="relative w-12 h-12">
        <div className="absolute inset-0 rounded-full border-4 border-slate-100" />
        <div className="absolute inset-0 rounded-full border-4 border-t-brand animate-spin" />
      </div>
      <p className="mt-4 text-sm font-medium text-slate-400">{text}</p>
    </div>
  );
}
