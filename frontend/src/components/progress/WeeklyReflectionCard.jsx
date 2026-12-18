import React, { useState, useEffect } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { api } from '../../services/api';
import { 
  Sparkles, CheckCircle2, AlertTriangle, TrendingUp, 
  TrendingDown, Minus, Target, Award, Users, RefreshCw, Calendar 
} from 'lucide-react';

export const WeeklyReflectionCard = () => {
  const { t } = useLanguage();
  const [reflection, setReflection] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [applying, setApplying] = useState(false);
  const [appliedMessage, setAppliedMessage] = useState('');

  const loadData = async () => {
    try {
      const res = await api.getLatestReflection();
      if (res.has_reflection) {
        setReflection(res.reflection);
      }
      const hist = await api.getReflectionHistory();
      setHistory(hist);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    setAppliedMessage('');
    try {
      const newRef = await api.generateWeeklyReflection();
      setReflection(newRef);
      const hist = await api.getReflectionHistory();
      setHistory(hist);
    } catch (e) {
      alert("Failed to generate weekly reflection.");
      console.error(e);
    } finally {
      setGenerating(false);
    }
  };

  const handleApply = async () => {
    if (!reflection) return;
    setApplying(true);
    try {
      const res = await api.applyWeeklyAdjustment(reflection.id);
      setAppliedMessage(res.message || "Adjustments applied to next week's plans!");
      setReflection(prev => ({ ...prev, applied: true }));
    } catch (e) {
      alert("Failed to apply adjustments.");
      console.error(e);
    } finally {
      setApplying(false);
    }
  };

  if (loading) {
    return (
      <div className="p-6 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-center text-xs text-slate-400">
        Loading weekly reflection...
      </div>
    );
  }

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 sm:p-7 shadow-xl space-y-6">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400 flex items-center space-x-1.5">
            <Sparkles className="w-4 h-4" />
            <span>{t('reflectionTitle')}</span>
          </span>
          <h3 className="text-xl font-black text-slate-900 dark:text-white mt-1">
            Weekly Progress Review & Adaptation
          </h3>
        </div>

        <button
          onClick={handleGenerate}
          disabled={generating}
          className="flex items-center space-x-2 px-4 py-2.5 rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-200 dark:border-indigo-900 text-indigo-700 dark:text-indigo-300 font-bold text-xs hover:bg-indigo-100 transition shadow-sm disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${generating ? 'animate-spin' : ''}`} />
          <span>{generating ? t('reflectionGenerating') : t('generateReflectionBtn')}</span>
        </button>
      </div>

      {!reflection ? (
        <div className="p-8 text-center bg-slate-50 dark:bg-slate-800/40 rounded-2xl border border-dashed border-slate-200 dark:border-slate-700 space-y-3">
          <Calendar className="w-10 h-10 text-slate-400 mx-auto" />
          <p className="text-sm font-semibold text-slate-700 dark:text-slate-300">
            No reflection generated for this week yet.
          </p>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            Click the button above to analyze your past 7 days of workouts, streaks, feedback, and pain trends!
          </p>
        </div>
      ) : (
        <div className="space-y-6 animate-in fade-in">
          
          {/* Summary Box */}
          <div className="p-4 sm:p-5 rounded-2xl bg-indigo-50/70 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900/40 text-sm text-slate-800 dark:text-slate-200 leading-relaxed font-medium">
            "{reflection.summary_text}"
          </div>

          {/* Doctor Advisory Warning (if flagged) */}
          {reflection.doctor_flag && (
            <div className="p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/50 border border-rose-300 dark:border-rose-800 flex items-start space-x-3 text-rose-900 dark:text-rose-200">
              <AlertTriangle className="w-6 h-6 text-rose-600 flex-shrink-0 mt-0.5" />
              <div>
                <h5 className="font-bold text-sm mb-1">{t('doctorWarning')}</h5>
                <p className="text-xs leading-relaxed">
                  Your sensation logs noted rising pain or persistent discomfort. For your safety, we have capped intensity and recommend consulting your physician before resuming higher-effort training.
                </p>
              </div>
            </div>
          )}

          {/* Wins & Watch-Outs Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            
            {/* Wins */}
            <div className="p-4 rounded-2xl bg-emerald-50/60 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-900/50 space-y-2">
              <div className="flex items-center space-x-2 text-xs font-bold text-emerald-800 dark:text-emerald-300 uppercase">
                <Award className="w-4 h-4 text-emerald-600" />
                <span>{t('weeklyWins')}</span>
              </div>
              <ul className="text-xs text-emerald-950 dark:text-emerald-200 space-y-1.5 list-disc list-inside">
                {reflection.wins.map((win, i) => (
                  <li key={i}>{win}</li>
                ))}
              </ul>
            </div>

            {/* Watch-Outs */}
            <div className="p-4 rounded-2xl bg-amber-50/60 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900/50 space-y-2">
              <div className="flex items-center space-x-2 text-xs font-bold text-amber-800 dark:text-amber-300 uppercase">
                <AlertTriangle className="w-4 h-4 text-amber-600" />
                <span>{t('watchOuts')}</span>
              </div>
              <ul className="text-xs text-amber-950 dark:text-amber-200 space-y-1.5 list-disc list-inside">
                {reflection.watch_outs.map((wo, i) => (
                  <li key={i}>{wo}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Next Week Adjustments Card */}
          <div className="p-5 rounded-2xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <Target className="w-5 h-5 text-indigo-600" />
                <h4 className="font-bold text-sm text-slate-900 dark:text-white">
                  {t('nextWeekAdjustments')}
                </h4>
              </div>

              <span className={`text-xs font-bold px-3 py-1 rounded-full border uppercase ${
                reflection.next_week_adjustments.intensity_change === 'increase'
                  ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
                  : (reflection.next_week_adjustments.intensity_change === 'decrease'
                      ? 'bg-amber-100 text-amber-800 border-amber-300'
                      : 'bg-blue-100 text-blue-800 border-blue-300')
              }`}>
                Intensity: {reflection.next_week_adjustments.intensity_change}
              </span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-100 dark:border-slate-800">
                <span className="text-slate-400 block mb-0.5">Target Frequency:</span>
                <b className="text-slate-800 dark:text-slate-100 text-sm">
                  {reflection.next_week_adjustments.suggested_days_per_week} Days / Week
                </b>
              </div>
              <div className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-100 dark:border-slate-800">
                <span className="text-slate-400 block mb-0.5">Focus Area:</span>
                <b className="text-slate-800 dark:text-slate-100 text-sm">
                  {reflection.next_week_adjustments.focus_area}
                </b>
              </div>
              <div className="sm:col-span-2 p-3 rounded-xl bg-white dark:bg-slate-900 border border-slate-100 dark:border-slate-800">
                <span className="text-slate-400 block mb-0.5">Attainable Tiny Goal:</span>
                <p className="font-semibold text-indigo-600 dark:text-indigo-400 text-xs">
                  🎯 {reflection.next_week_adjustments.tiny_goal}
                </p>
              </div>
            </div>

            {/* Apply Button */}
            {!reflection.applied ? (
              <button
                onClick={handleApply}
                disabled={applying}
                className="w-full py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs shadow-md transition disabled:opacity-50"
              >
                {applying ? "Applying..." : t('applyAdjustmentsBtn')}
              </button>
            ) : (
              <div className="p-3 rounded-xl bg-emerald-500 text-white font-bold text-center text-xs shadow flex items-center justify-center space-x-2">
                <CheckCircle2 className="w-4 h-4" />
                <span>{appliedMessage || t('appliedSuccess')}</span>
              </div>
            )}
          </div>

          {/* Family Breakdown (if available) */}
          {reflection.stats?.family_breakdown && reflection.stats.family_breakdown.length > 0 && (
            <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 space-y-2">
              <div className="flex items-center space-x-2 text-xs font-bold text-slate-800 dark:text-slate-200">
                <Users className="w-4 h-4 text-indigo-600" />
                <span>{t('familyBreakdownTitle')}</span>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                {reflection.stats.family_breakdown.map((fm, idx) => (
                  <div key={idx} className="p-2.5 rounded-xl bg-white dark:bg-slate-900 border border-slate-100 dark:border-slate-800 text-xs">
                    <span className="font-bold text-slate-800 dark:text-white block">{fm.name}</span>
                    <span className="text-slate-500 text-[11px]">{fm.workouts_completed} workouts ({fm.total_minutes}m)</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
