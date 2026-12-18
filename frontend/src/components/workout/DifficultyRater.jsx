import React, { useState } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { api } from '../../services/api';
import { ThumbsUp, Smile, AlertCircle, CheckCircle2 } from 'lucide-react';

export const DifficultyRater = ({ workoutId, onFeedbackSubmitted }) => {
  const { t } = useLanguage();
  const [selected, setSelected] = useState(null);
  const [notes, setNotes] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const handleRate = async (rating) => {
    setSelected(rating);
    setSubmitting(true);
    try {
      await api.submitFeedback(workoutId, rating, notes);
      setSubmitted(true);
      if (onFeedbackSubmitted) onFeedbackSubmitted(rating);
    } catch (e) {
      console.error(e);
    } finally {
      setSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <div className="p-4 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-center animate-in fade-in">
        <CheckCircle2 className="w-8 h-8 text-emerald-600 mx-auto mb-2" />
        <p className="text-sm font-bold text-emerald-900 dark:text-emerald-200">
          {t('feedbackRecorded')}
        </p>
        <p className="text-xs text-emerald-700 dark:text-emerald-300 mt-1">
          Your adaptive difficulty has adjusted future plans safely.
        </p>
      </div>
    );
  }

  return (
    <div className="p-5 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-center space-y-3">
      <h4 className="text-sm font-bold text-slate-800 dark:text-slate-200">
        {t('howWasIt')}
      </h4>
      
      <div className="grid grid-cols-3 gap-2">
        <button
          onClick={() => handleRate('too_easy')}
          disabled={submitting}
          className="p-3 rounded-xl border border-blue-200 dark:border-blue-900 bg-white dark:bg-slate-700 hover:bg-blue-50 text-slate-800 dark:text-slate-100 font-semibold text-xs flex flex-col items-center justify-center space-y-1.5 transition active:scale-95"
        >
          <ThumbsUp className="w-5 h-5 text-blue-500" />
          <span>{t('tooEasy')}</span>
        </button>

        <button
          onClick={() => handleRate('just_right')}
          disabled={submitting}
          className="p-3 rounded-xl border border-emerald-200 dark:border-emerald-900 bg-white dark:bg-slate-700 hover:bg-emerald-50 text-slate-800 dark:text-slate-100 font-semibold text-xs flex flex-col items-center justify-center space-y-1.5 transition active:scale-95"
        >
          <Smile className="w-5 h-5 text-emerald-500" />
          <span>{t('justRight')}</span>
        </button>

        <button
          onClick={() => handleRate('too_hard')}
          disabled={submitting}
          className="p-3 rounded-xl border border-amber-200 dark:border-amber-900 bg-white dark:bg-slate-700 hover:bg-amber-50 text-slate-800 dark:text-slate-100 font-semibold text-xs flex flex-col items-center justify-center space-y-1.5 transition active:scale-95"
        >
          <AlertCircle className="w-5 h-5 text-amber-500" />
          <span>{t('tooHard')}</span>
        </button>
      </div>
    </div>
  );
};
