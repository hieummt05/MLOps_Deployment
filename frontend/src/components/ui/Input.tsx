'use client';
import { clsx } from 'clsx';
import { forwardRef,InputHTMLAttributes,ReactNode,SelectHTMLAttributes,TextareaHTMLAttributes } from 'react';

/* ─── Text Input ─── */
export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  variant?: 'light' | 'dark';
  label?: string;
  error?: string;
  icon?: ReactNode;
}

const Input = forwardRef<HTMLInputElement, InputProps>(
  ({ className, variant = 'light', label, error, icon, id, ...props }, ref) => {
    const inputId = id || label?.toLowerCase().replace(/\s+/g, '-');
    const variants = {
      light: 'bg-slate-50 border-slate-200 text-slate-900 placeholder:text-slate-400 focus:ring-brand focus:border-brand',
      dark: 'bg-white/5 border-white/10 text-white placeholder:text-white/40 focus:ring-brand focus:border-brand',
    };

    return (
      <div className="w-full">
        {label && (
          <label htmlFor={inputId} className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
            {label}
          </label>
        )}
        <div className="relative">
          {icon && (
            <div className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400">
              {icon}
            </div>
          )}
          <input
            ref={ref}
            id={inputId}
            className={clsx(
              'w-full border rounded-xl px-4 py-3 text-sm transition-all duration-200',
              'focus:outline-none focus:ring-2',
              icon && 'pl-11',
              error && 'border-red-300 focus:ring-red-400',
              !error && variants[variant],
              className,
            )}
            {...props}
          />
        </div>
        {error && <p className="mt-1.5 text-xs text-red-500 font-medium">{error}</p>}
      </div>
    );
  }
);
Input.displayName = 'Input';

/* ─── Textarea ─── */
export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  variant?: 'light' | 'dark';
  label?: string;
  error?: string;
}

const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  ({ className, variant = 'light', label, error, id, ...props }, ref) => {
    const textareaId = id || label?.toLowerCase().replace(/\s+/g, '-');
    const variants = {
      light: 'bg-slate-50 border-slate-200 text-slate-900 placeholder:text-slate-400 focus:ring-brand focus:border-brand',
      dark: 'bg-white/5 border-white/10 text-white placeholder:text-white/40 focus:ring-brand focus:border-brand',
    };

    return (
      <div className="w-full">
        {label && (
          <label htmlFor={textareaId} className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
            {label}
          </label>
        )}
        <textarea
          ref={ref}
          id={textareaId}
          className={clsx(
            'w-full border rounded-xl px-4 py-3 text-sm transition-all duration-200 resize-y min-h-[100px]',
            'focus:outline-none focus:ring-2',
            error && 'border-red-300 focus:ring-red-400',
            !error && variants[variant],
            className,
          )}
          {...props}
        />
        {error && <p className="mt-1.5 text-xs text-red-500 font-medium">{error}</p>}
      </div>
    );
  }
);
Textarea.displayName = 'Textarea';

/* ─── Select ─── */
export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  variant?: 'light' | 'dark';
  label?: string;
}

const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ className, variant = 'light', label, id, children, ...props }, ref) => {
    const selectId = id || label?.toLowerCase().replace(/\s+/g, '-');
    const variants = {
      light: 'bg-slate-50 border-slate-200 text-slate-900 focus:ring-brand',
      dark: 'bg-white/5 border-white/10 text-white focus:ring-brand',
    };

    return (
      <div className="w-full">
        {label && (
          <label htmlFor={selectId} className="block text-xs font-bold text-slate-500 uppercase tracking-wider mb-2">
            {label}
          </label>
        )}
        <select
          ref={ref}
          id={selectId}
          className={clsx(
            'w-full border rounded-xl px-4 py-3 text-sm transition-all duration-200',
            'focus:outline-none focus:ring-2 appearance-none',
            'bg-[length:16px_16px] bg-[right_12px_center] bg-no-repeat',
            "bg-[url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%2394a3b8' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E\")]",
            variants[variant],
            className,
          )}
          {...props}
        >
          {children}
        </select>
      </div>
    );
  }
);
Select.displayName = 'Select';

export { Input,Select,Textarea };
export default Input;
