import React, { useState } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { useAuth } from '../../context/AuthContext';
import { api } from '../../services/api';
import { ShieldAlert, Lock, CheckCircle2 } from 'lucide-react';

export const ConsentModal = ({ onConsentAccepted }) => {
  const { t } = useLanguage();
  const { refreshUser } = useAuth();
  const [submitting, setSubmitting] = useState(false);

  const handleAccept = async () => {
    setSubmitting(true);
    try {
      await api.submitConsent(true);
      await refreshUser();
      if (onConsentAccepted) onConsentAccepted();
    } catch (e) {
      console.error(e);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 backdrop-blur-sm p-4">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 sm:p-8 max-w-lg w-full shadow-2xl animate-in fade-in zoom-in-95 duration-200">
        
        {/* Header Icon */}
        <div className="w-16 h-16 rounded-2xl bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-900 flex items-center justify-center text-blue-600 dark:text-blue-400 mx-auto mb-5">
          <ShieldAlert className="w-8 h-8" />
        </div>

        <h2 className="text-xl sm:text-2xl font-bold text-center text-slate-900 dark:text-white mb-4">
          {t('consentTitle')}
        </h2>

        {/* Content Box */}
        <div className="bg-blue-50/60 dark:bg-blue-950/30 border border-blue-100 dark:border-blue-900/50 rounded-2xl p-4 sm:p-5 mb-6 text-sm text-slate-700 dark:text-slate-300 space-y-3 leading-relaxed">
          <p className="font-semibold text-blue-900 dark:text-blue-200">
            {t('consentText')}
          </p>
          <ul className="space-y-2 pt-2 text-xs sm:text-sm border-t border-blue-200/50 dark:border-blue-900/50">
            <li className="flex items-start space-x-2">
              <CheckCircle2 className="w-4 h-4 text-blue-600 mt-0.5 flex-shrink-0" />
              <span>We never diagnose diseases or prescribe medical treatments.</span>
            </li>
            <li className="flex items-start space-x-2">
              <CheckCircle2 className="w-4 h-4 text-blue-600 mt-0.5 flex-shrink-0" />
              <span>Your health descriptions are encrypted at rest with military-grade encryption.</span>
            </li>
            <li className="flex items-start space-x-2">
              <CheckCircle2 className="w-4 h-4 text-blue-600 mt-0.5 flex-shrink-0" />
              <span>You retain full ownership and can delete all your data at any time.</span>
            </li>
          </ul>
        </div>

        {/* Button */}
        <button
          onClick={handleAccept}
          disabled={submitting}
          className="w-full py-4 px-6 rounded-2xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-base shadow-lg shadow-blue-600/30 transition-all flex items-center justify-center space-x-2 disabled:opacity-50"
        >
          <Lock className="w-5 h-5" />
          <span>{submitting ? "Securing Consent..." : t('consentButton')}</span>
        </button>
      </div>
    </div>
  );
};
