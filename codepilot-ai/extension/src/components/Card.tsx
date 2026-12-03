import React from 'react';

export interface CardProps {
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
}

export const Card: React.FC<CardProps> = ({ children, className = '', onClick }) => {
  return (
    <div
      onClick={onClick}
      className={`bg-[#EAE2E0] border border-[#C1BBB9] rounded-lg p-3.5 ${
        onClick ? 'cursor-pointer hover:bg-[#E2D9D7] transition-colors' : ''
      } ${className}`}
    >
      {children}
    </div>
  );
};
