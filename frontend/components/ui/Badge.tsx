import React from 'react';

export type BadgeVariant = 'primary' | 'secondary' | 'accent' | 'success' | 'danger' | 'warning' | 'info' | 'neutral';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
  children: React.ReactNode;
  gradient?: boolean;
}

export default function Badge({
  variant = 'neutral',
  gradient = false,
  className = '',
  children,
  ...props
}: BadgeProps) {
  const baseStyles = `
    inline-flex items-center justify-center
    px-3 py-1 rounded-full text-xs font-medium
    transition-all duration-200
  `;

  const variantStyles = {
    primary: gradient
      ? 'bg-gradient-to-r from-[#FF6B6B] to-[#FF8E8E] text-white'
      : 'bg-[#FF6B6B] text-white',
    secondary: 'bg-[#4ECDC4] text-white',
    accent: 'bg-[#45B7D1] text-white',
    success: 'bg-emerald-100 text-emerald-700',
    danger: 'bg-red-100 text-red-700',
    warning: 'bg-amber-100 text-amber-700',
    info: 'bg-blue-100 text-blue-700',
    neutral: 'bg-gray-100 text-gray-700',
  };

  return (
    <span
      className={`${baseStyles} ${variantStyles[variant]} ${className}`.trim()}
      {...props}
    >
      {children}
    </span>
  );
}
