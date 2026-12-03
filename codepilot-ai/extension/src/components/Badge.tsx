import React from 'react';

export interface BadgeProps {
  children: React.ReactNode;
  variant?: 'default' | 'success' | 'warning' | 'error' | 'outline';
  size?: 'sm' | 'md';
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'default',
  size = 'md',
  className = '',
}) => {
  const sizeClasses = size === 'sm' ? 'px-1.5 py-0.5 text-xs' : 'px-2 py-0.5 text-xs font-medium';

  const variantClasses = {
    default: 'bg-[#DDD4D2] text-[#2C2C2C] border border-[#C1BBB9]',
    success: 'bg-[#E1ECE5] text-[#2E6B47] border border-[#A3C9B2]',
    warning: 'bg-[#FAECD9] text-[#9A5808] border border-[#E8C899]',
    error: 'bg-[#FBE6E5] text-[#A6342E] border border-[#E8A8A5]',
    outline: 'bg-transparent text-[#2C2C2C] border border-[#C1BBB9]',
  }[variant];

  return (
    <span
      className={`inline-flex items-center justify-center rounded uppercase tracking-wider ${sizeClasses} ${variantClasses} ${className}`}
    >
      {children}
    </span>
  );
};
