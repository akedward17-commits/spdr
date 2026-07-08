import React from 'react';

export type ButtonVariant = 'primary' | 'secondary' | 'danger' | 'success' | 'ghost';
export type ButtonSize = 'sm' | 'md' | 'lg';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  fullWidth?: boolean;
  children: React.ReactNode;
}

export default function Button({
  variant = 'primary',
  size = 'md',
  fullWidth = false,
  className = '',
  children,
  disabled,
  ...props
}: ButtonProps) {
  const baseStyles = `
    inline-flex items-center justify-center font-medium
    transition-all duration-200 ease-out
    focus:outline-none focus:ring-2 focus:ring-offset-2
    disabled:opacity-50 disabled:cursor-not-allowed
  `;

  const variantStyles = {
    primary: `
      bg-gradient-to-r from-[#FF6B6B] via-[#4ECDC4] to-[#45B7D1]
      text-white shadow-md hover:shadow-lg hover:scale-[1.02]
      focus:ring-[#FF6B6B]
    `,
    secondary: `
      bg-white text-[#FF6B6B] border-2 border-[#FF6B6B]
      hover:bg-[#FF6B6B] hover:text-white
      focus:ring-[#FF6B6B]
    `,
    danger: `
      bg-[#FF6B6B] text-white shadow-md
      hover:bg-[#FF5252] hover:shadow-lg hover:scale-[1.02]
      focus:ring-[#FF6B6B]
    `,
    success: `
      bg-[#4ECDC4] text-white shadow-md
      hover:bg-[#3DBDB4] hover:shadow-lg hover:scale-[1.02]
      focus:ring-[#4ECDC4]
    `,
    ghost: `
      bg-transparent text-[#333] hover:bg-gray-100
      focus:ring-gray-300
    `,
  };

  const sizeStyles = {
    sm: 'px-4 py-2 text-sm rounded-[20px]',
    md: 'px-6 py-3 text-base rounded-[30px]',
    lg: 'px-8 py-4 text-lg rounded-[30px]',
  };

  const widthStyle = fullWidth ? 'w-full' : '';

  return (
    <button
      className={`${baseStyles} ${variantStyles[variant]} ${sizeStyles[size]} ${widthStyle} ${className}`.trim()}
      disabled={disabled}
      {...props}
    >
      {children}
    </button>
  );
}
