import React from 'react';
import { SupportedLanguage } from '../api/types';

export interface LanguageSelectorProps {
  value: SupportedLanguage;
  onChange: (lang: SupportedLanguage) => void;
  compatibilityMap?: Record<SupportedLanguage, { verified: boolean; status?: string }>;
  disabled?: boolean;
}

export const LanguageSelector: React.FC<LanguageSelectorProps> = ({
  value,
  onChange,
  compatibilityMap,
  disabled = false,
}) => {
  const options: Array<{ id: SupportedLanguage; label: string }> = [
    { id: 'python', label: 'Python' },
    { id: 'java', label: 'Java' },
    { id: 'cpp', label: 'C++' },
    { id: 'typescript', label: 'TypeScript' },
  ];

  return (
    <div className="flex flex-wrap gap-1.5">
      {options.map((opt) => {
        const isSelected = value === opt.id;
        const compat = compatibilityMap?.[opt.id];
        const isVerified = compat?.verified ?? true;

        return (
          <button
            key={opt.id}
            type="button"
            disabled={disabled}
            onClick={() => onChange(opt.id)}
            className={`px-2.5 py-1 text-xs rounded border transition-all flex items-center gap-1.5 ${
              isSelected
                ? 'bg-black text-white border-black font-medium'
                : 'bg-[#F2EBEA] text-[#2C2C2C] border-[#C1BBB9] hover:bg-[#EAE2E0]'
            }`}
          >
            <span>{opt.label}</span>
            {compat && (
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  isVerified ? 'bg-[#2E6B47]' : 'bg-[#9A5808]'
                }`}
                title={isVerified ? 'Empirically verified in Docker' : 'Unverified in empirical audit'}
              />
            )}
          </button>
        );
      })}
    </div>
  );
};
