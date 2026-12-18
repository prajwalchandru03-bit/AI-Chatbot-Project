import React, { useState, useEffect } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { api } from '../../services/api';
import { WeeklyReflectionCard } from './WeeklyReflectionCard';
import { Flame, Clock, Award, FileDown, CheckCircle2, TrendingUp, Calendar } from 'lucide-react';

export const ProgressView = () => {
  const { t } = useLanguage();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    api.getProgressStats()
      .then(data => {
        setStats(data);
        setLoading(false);
      })
      .catch(e => {
        console.error(e);
        setLoading(false);
      });
  }, []);

  const handleDownloadPDF = async () => {
    setDownloading(true);
    try {
      await api.downloadDoctorSummaryPDF();
    } catch (e) {
      alert("Failed to download PDF. Please ensure you have generated at least one plan.");
      console.error(e);
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto p-12 text-center text-slate-400">
        Loading progress & analytics...
      </div>
    );
  }

  const streak = stats?.streak_days || 0;
  const totalMinutes = stats?.total_minutes || 0;
  const totalWorkouts = stats?.total_workouts || 0;
  const weekly = stats?.weekly_chart || [];

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 space-y-8 animate-in fade-in">
      
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
            {t('progress')}
          </h2>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Track daily consistency, minutes exercised, and share records with your physician.
          </p>
        </div>

        <button
          onClick={handleDownloadPDF}
          disabled={downloading}
          className="flex items-center justify-center space-x-2 px-5 py-3 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm shadow-lg shadow-indigo-600/30 transition-all disabled:opacity-50"
        >
          <FileDown className="w-5 h-5" />
          <span>{downloading ? "Preparing PDF..." : t('downloadDoctorSummary')}</span>
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        
        {/* Streak */}
        <div className="bg-gradient-to-br from-amber-500 to-orange-600 text-white p-6 rounded-3xl shadow-xl flex items-center justify-between">
          <div>
            <span className="text-xs uppercase font-bold tracking-wider opacity-80">
              {t('streak')}
            </span>
            <div className="text-4xl font-black mt-1">
              {streak} <span className="text-lg font-medium">Days</span>
            </div>
            <p className="text-xs opacity-90 mt-1">Keep the momentum going!</p>
          </div>
          <div className="w-14 h-14 rounded-2xl bg-white/20 flex items-center justify-center">
            <Flame className="w-8 h-8 text-white fill-white" />
          </div>
        </div>

        {/* Minutes */}
        <div className="bg-gradient-to-br from-blue-600 to-indigo-700 text-white p-6 rounded-3xl shadow-xl flex items-center justify-between">
          <div>
            <span className="text-xs uppercase font-bold tracking-wider opacity-80">
              {t('totalMinutes')}
            </span>
            <div className="text-4xl font-black mt-1">
              {totalMinutes} <span className="text-lg font-medium">Mins</span>
            </div>
            <p className="text-xs opacity-90 mt-1">Cardio & mobility combined</p>
          </div>
          <div className="w-14 h-14 rounded-2xl bg-white/20 flex items-center justify-center">
            <Clock className="w-8 h-8 text-white" />
          </div>
        </div>

        {/* Workouts */}
        <div className="bg-gradient-to-br from-emerald-600 to-teal-700 text-white p-6 rounded-3xl shadow-xl flex items-center justify-between">
          <div>
            <span className="text-xs uppercase font-bold tracking-wider opacity-80">
              {t('workoutsCompleted')}
            </span>
            <div className="text-4xl font-black mt-1">
              {totalWorkouts} <span className="text-lg font-medium">Sessions</span>
            </div>
            <p className="text-xs opacity-90 mt-1">Safely guided routines</p>
          </div>
          <div className="w-14 h-14 rounded-2xl bg-white/20 flex items-center justify-center">
            <Award className="w-8 h-8 text-white" />
          </div>
        </div>
      </div>

      {/* FEATURE B: Weekly Reflection Card */}
      <WeeklyReflectionCard />

      {/* 7-Day Weekly Compliance Chart */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 sm:p-7 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Calendar className="w-5 h-5 text-blue-600" />
            <h3 className="font-bold text-base sm:text-lg text-slate-900 dark:text-white">
              7-Day Activity Compliance
            </h3>
          </div>
          <span className="text-xs text-slate-400">Past 7 days</span>
        </div>

        <div className="grid grid-cols-7 gap-2 pt-4">
          {weekly.map((item, idx) => (
            <div key={idx} className="flex flex-col items-center space-y-2">
              <div className="w-full bg-slate-100 dark:bg-slate-800 rounded-2xl h-32 flex items-end p-1 relative overflow-hidden">
                <div
                  className={`w-full rounded-xl transition-all duration-500 ${
                    item.completed
                      ? 'bg-gradient-to-t from-blue-600 to-emerald-500'
                      : 'bg-slate-200 dark:bg-slate-700'
                  }`}
                  style={{ height: item.completed ? `${Math.min(100, Math.max(25, item.minutes * 2.5))}%` : '10%' }}
                />
              </div>
              <span className="text-xs font-bold text-slate-700 dark:text-slate-300">
                {item.day}
              </span>
              <span className="text-[11px] text-slate-400">
                {item.completed ? `${item.minutes}m` : '-'}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Adaptive Feedback Breakdown */}
      {stats?.feedback_counts && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-xl">
          <h3 className="font-bold text-base text-slate-900 dark:text-white mb-4 flex items-center space-x-2">
            <TrendingUp className="w-5 h-5 text-indigo-600" />
            <span>Difficulty Feedback History</span>
          </h3>
          <div className="grid grid-cols-3 gap-4 text-center">
            <div className="p-4 rounded-2xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900">
              <div className="text-2xl font-black text-blue-600">{stats.feedback_counts.too_easy}</div>
              <div className="text-xs font-semibold text-slate-600 dark:text-slate-300 mt-1">Too Easy</div>
            </div>
            <div className="p-4 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900">
              <div className="text-2xl font-black text-emerald-600">{stats.feedback_counts.just_right}</div>
              <div className="text-xs font-semibold text-slate-600 dark:text-slate-300 mt-1">Just Right</div>
            </div>
            <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900">
              <div className="text-2xl font-black text-amber-600">{stats.feedback_counts.too_hard}</div>
              <div className="text-xs font-semibold text-slate-600 dark:text-slate-300 mt-1">Too Hard</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
