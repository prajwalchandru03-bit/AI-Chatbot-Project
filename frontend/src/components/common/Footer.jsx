import React from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { ShieldCheck, Heart } from 'lucide-react';

export const Footer = () => {
  const { t } = useLanguage();

  return (
    <footer className="mt-auto border-t border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/80 py-4 px-4 text-center">
      <div className="max-w-4xl mx-auto flex flex-col items-center justify-center space-y-2">
        <div className="flex items-center space-x-1.5 text-xs sm:text-sm font-semibold text-slate-700 dark:text-slate-300">
          <ShieldCheck className="w-4 h-4 text-blue-600 dark:text-blue-400" />
          <span>Clinical & Safety Disclaimer</span>
        </div>
        <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 max-w-2xl leading-relaxed">
          {t('disclaimerFooter')}
        </p>
        <p className="text-[11px] text-slate-400 dark:text-slate-500">
          FitGuide v1.0 • Built with safe rule-based guardrails & encrypted health storage
        </p>
      </div>
    </footer>
  );
};
