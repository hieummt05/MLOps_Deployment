'use client';
import { clsx } from 'clsx';
import { HTMLAttributes,forwardRef } from 'react';

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'light' | 'dark' | 'glass';
  hover?: boolean;
  padding?: 'sm' | 'md' | 'lg' | 'none';
}

const Card = forwardRef<HTMLDivElement, CardProps>(
  ({ className, variant = 'light', hover = false, padding = 'md', children, ...props }, ref) => {
    const variants = {
      light: 'bg-white border border-slate-100 shadow-sm',
      dark: 'bg-slate-900 border border-white/10 text-white shadow-2xl',
      glass: 'bg-white/70 backdrop-blur-xl border border-slate-200/60 shadow-lg',
    };

    const paddings = {
      none: '',
      sm: 'p-4 md:p-5',
      md: 'p-6 md:p-8',
      lg: 'p-8 md:p-10',
    };

    const hoverStyles = hover
      ? 'hover:shadow-xl hover:-translate-y-1 hover:border-brand/20 cursor-pointer transition-all duration-300'
      : 'transition-shadow duration-200';

    return (
      <div
        ref={ref}
        className={clsx(
          'rounded-2xl md:rounded-3xl',
          variants[variant],
          paddings[padding],
          hoverStyles,
          className,
        )}
        {...props}
      >
        {children}
      </div>
    );
  }
);

Card.displayName = 'Card';
export default Card;
