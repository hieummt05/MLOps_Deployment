'use client';
import { clsx } from 'clsx';
import { Loader2 } from 'lucide-react';
import { ButtonHTMLAttributes,forwardRef } from 'react';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline' | 'brand';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  icon?: React.ReactNode;
}

const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = 'primary', size = 'md', loading, disabled, icon, children, ...props }, ref) => {
    const baseStyles = 'inline-flex items-center justify-center gap-2 font-bold uppercase tracking-wider rounded-2xl transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 active:scale-[0.97]';
    
    const variants = {
      primary: 'bg-slate-900 text-white hover:bg-slate-800 shadow-xl shadow-slate-200/40 focus:ring-slate-500',
      secondary: 'bg-slate-100 text-slate-700 hover:bg-slate-200 border border-slate-200 focus:ring-slate-400',
      ghost: 'text-slate-500 hover:text-slate-700 hover:bg-slate-50 focus:ring-slate-300',
      danger: 'bg-red-500 text-white hover:bg-red-600 shadow-lg shadow-red-200/40 focus:ring-red-400',
      outline: 'border-2 border-slate-200 text-slate-700 hover:border-slate-300 hover:bg-slate-50 focus:ring-slate-300',
      brand: 'bg-brand text-white hover:bg-brand/90 shadow-lg shadow-brand/20 hover:shadow-xl hover:shadow-brand/30 focus:ring-brand/50',
    };

    const sizes = {
      sm: 'text-[11px] px-4 py-2',
      md: 'text-xs px-6 py-3',
      lg: 'text-sm px-8 py-4',
    };

    return (
      <button
        ref={ref}
        disabled={disabled || loading}
        className={clsx(
          baseStyles,
          variants[variant],
          sizes[size],
          (disabled || loading) && 'opacity-50 cursor-not-allowed active:scale-100',
          className,
        )}
        {...props}
      >
        {loading ? (
          <>
            <Loader2 className="w-4 h-4 animate-spin" />
            <span>Processing...</span>
          </>
        ) : (
          <>
            {icon && <span className="flex-shrink-0">{icon}</span>}
            {children}
          </>
        )}
      </button>
    );
  }
);

Button.displayName = 'Button';
export default Button;
