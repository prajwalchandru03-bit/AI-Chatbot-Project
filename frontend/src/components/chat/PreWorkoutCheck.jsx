import React, { useState } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { api } from '../../services/api';
import { Sparkles, AlertCircle, CheckCircle, BatteryMedium, AlertTriangle } from 'lucide-react';

export const PreWorkoutCheck = ({ onCheckCompleted, onClose }) => {
  const { t } = useLanguage();
  const [pain, setPain] = useState(false);
  const [painDesc, setPainDesc] = useState('');
  const [dizziness, setDizziness] = useState(false);
  const [energyLevel, setEnergyLevel] = useState('normal');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (overrideState = null) => {
    setSubmitting(true);
    const payload = overrideState || {
      pain,
      pain_description: pain ? painDesc : '',
      dizziness,
      energy_level: energyLevel
    };

    try {
      const res = await api.preWorkoutCheck(payload);
      if (onCheckCompleted) onCheckCompleted(res);
      if (onClose) onClose();
    } catch (e) {
      console.error(e);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 sm:p-7 max-w-md w-full shadow-2xl animate-in zoom-in-95 duration-200">
        
        <div className="w-12 h-12 rounded-2xl bg-blue-100 dark:bg-blue-950 text-blue-600 dark:text-blue-400 flex items-center justify-center mx-auto mb-3">
          <Sparkles className="w-6 h-6" />
        </div>

        <h3 className="text-xl font-bold text-center text-slate-900 dark:text-white mb-2">
          {t('preCheckTitle')}
        </h3>
        <p className="text-sm text-center text-slate-600 dark:text-slate-400 mb-6">
          {t('preCheckQuestion')}
        </p>

        {/* Quick Choices */}
        <div className="space-y-3 mb-6">
          <button
            onClick={() => handleSubmit({ pain: false, dizziness: false, energy_level: 'normal' })}
            disabled={submitting}
            className="w-full p-3.5 rounded-2xl border border-emerald-200 dark:border-emerald-800 bg-emerald-50/70 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-200 font-semibold text-sm flex items-center justify-between hover:bg-emerald-100 transition"
          >
            <div className="flex items-center space-x-2.5">
              <CheckCircle className="w-5 h-5 text-emerald-600" />
              <span>{t('feelingGood')}</span>
            </div>
            <span className="text-xs">Standard plan →</span>
          </button>

          <button
            onClick={() => setPain(!pain)}
            className={`w-full p-3.5 rounded-2xl border text-sm font-semibold flex items-center justify-between transition ${
              pain 
                ? 'border-amber-400 bg-amber-50 text-amber-900 dark:bg-amber-950 dark:text-amber-200' 
                : 'border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
            }`}
          >
            <div className="flex items-center space-x-2.5">
              <AlertCircle className="w-5 h-5 text-amber-500" />
              <span>{t('inPain')}</span>
            </div>
            <span className="text-xs">{pain ? 'Selected' : 'Describe area'}</span>
          </button>

          {pain && (
            <div className="p-3 bg-amber-50/80 dark:bg-amber-950/30 rounded-2xl border border-amber-200 dark:border-amber-900 animate-in fade-in">
              <label className="block text-xs font-semibold text-amber-900 dark:text-amber-200 mb-1">
                Where does it hurt?
              </label>
              <input
                type="text"
                value={painDesc}
                onChange={(e) => setPainDesc(e.target.value)}
                placeholder="e.g. Right shoulder, lower back, left ankle"
                className="w-full px-3 py-2 text-sm rounded-xl border border-amber-300 dark:border-amber-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white mb-2"
              />
              <button
                onClick={() => handleSubmit({ pain: true, pain_description: painDesc || "joint pain", dizziness: false, energy_level: energyLevel })}
                className="w-full py-2 bg-amber-600 hover:bg-amber-700 text-white rounded-xl text-xs font-bold"
              >
                Apply Pain-Protection Routine
              </button>
            </div>
          )}

          <button
            onClick={() => handleSubmit({ pain: false, dizziness: true, energy_level: 'low' })}
            className="w-full p-3.5 rounded-2xl border border-rose-200 dark:border-rose-900 bg-rose-50/70 dark:bg-rose-950/40 text-rose-800 dark:text-rose-200 font-semibold text-sm flex items-center justify-between hover:bg-rose-100 transition"
          >
            <div className="flex items-center space-x-2.5">
              <AlertTriangle className="w-5 h-5 text-rose-600" />
              <span>{t('dizzy')}</span>
            </div>
            <span className="text-xs text-rose-600 font-bold">Skip for safety</span>
          </button>

          <button
            onClick={() => handleSubmit({ pain: false, dizziness: false, energy_level: 'low' })}
            className="w-full p-3.5 rounded-2xl border border-blue-200 dark:border-blue-900 bg-blue-50/70 dark:bg-blue-950/40 text-blue-800 dark:text-blue-200 font-semibold text-sm flex items-center justify-between hover:bg-blue-100 transition"
          >
            <div className="flex items-center space-x-2.5">
              <BatteryMedium className="w-5 h-5 text-blue-600" />
              <span>{t('lowEnergy')}</span>
            </div>
            <span className="text-xs">Gentle recovery →</span>
          </button>
        </div>

        <button
          onClick={onClose}
          className="w-full py-2 text-xs font-medium text-slate-500 hover:text-slate-800 dark:hover:text-slate-300 text-center"
        >
          Close / Keep Current Plan
        </button>
      </div>
    </div>
  );
};
