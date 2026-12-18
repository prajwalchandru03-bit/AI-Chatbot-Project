import React, { useState } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { Users, Clock, AlertTriangle, Check, Sparkles } from 'lucide-react';

export const FamilyWorkoutModal = ({ members, onGenerate, onClose, loading }) => {
  const { t } = useLanguage();
  const [selectedIds, setSelectedIds] = useState(members.map(m => m.id));
  const [duration, setDuration] = useState(15);

  const toggleMember = (id) => {
    setSelectedIds(prev => 
      prev.includes(id) ? prev.filter(mId => mId !== id) : [...prev, id]
    );
  };

  const handleStart = () => {
    if (selectedIds.length === 0) {
      alert("Please select at least one family member.");
      return;
    }
    onGenerate(selectedIds, duration);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 sm:p-7 max-w-lg w-full shadow-2xl animate-in zoom-in-95 duration-200">
        
        <div className="flex items-center space-x-3 mb-4">
          <div className="w-12 h-12 rounded-2xl bg-indigo-50 dark:bg-indigo-950 text-indigo-600 dark:text-indigo-400 flex items-center justify-center shadow-md">
            <Users className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">
              {t('startFamilyWorkout')}
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Personalized adaptations for every generation joining today
            </p>
          </div>
        </div>

        {/* Member Selector */}
        <div className="space-y-2 mb-5">
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-400">
            {t('selectMembersPrompt')}
          </label>
          <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
            {members.map(m => {
              const isSelected = selectedIds.includes(m.id);
              return (
                <div
                  key={m.id}
                  onClick={() => toggleMember(m.id)}
                  className={`p-3 rounded-2xl border cursor-pointer flex items-center justify-between transition ${
                    isSelected
                      ? 'border-indigo-400 bg-indigo-50/70 dark:bg-indigo-950/40 text-indigo-950 dark:text-indigo-200 font-semibold'
                      : 'border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <div className={`w-5 h-5 rounded-lg border flex items-center justify-center text-white ${
                      isSelected ? 'bg-indigo-600 border-indigo-600' : 'border-slate-300 dark:border-slate-600'
                    }`}>
                      {isSelected && <Check className="w-3.5 h-3.5 stroke-[3]" />}
                    </div>
                    <div>
                      <span className="text-sm">{m.name}</span>
                      <span className="ml-2 text-xs opacity-75 font-normal">
                        ({m.age} yrs • {m.age < 18 ? "Child" : (m.age >= 65 ? "Senior" : "Adult")})
                      </span>
                    </div>
                  </div>
                  <span className="text-xs capitalize px-2 py-0.5 rounded-full bg-white/80 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                    {m.risk_level} Risk
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Duration Selector */}
        <div className="space-y-2 mb-6">
          <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-400">
            {t('chooseDuration')}
          </label>
          <div className="grid grid-cols-3 gap-2">
            {[10, 15, 20].map(mins => (
              <button
                key={mins}
                type="button"
                onClick={() => setDuration(mins)}
                className={`py-3 rounded-2xl border text-sm font-bold flex items-center justify-center space-x-1.5 transition ${
                  duration === mins
                    ? 'border-indigo-600 bg-indigo-600 text-white shadow-md shadow-indigo-600/20'
                    : 'border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-100'
                }`}
              >
                <Clock className="w-4 h-4" />
                <span>{mins} Mins</span>
              </button>
            ))}
          </div>
        </div>

        {/* Buttons */}
        <div className="flex space-x-3">
          <button
            type="button"
            onClick={onClose}
            className="flex-1 py-3.5 rounded-2xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold text-sm hover:bg-slate-200"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleStart}
            disabled={loading || selectedIds.length === 0}
            className="flex-1 py-3.5 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm shadow-lg shadow-indigo-600/30 transition flex items-center justify-center space-x-2 disabled:opacity-50"
          >
            <Sparkles className="w-4 h-4" />
            <span>{loading ? "Evaluating Safety..." : t('generateFamilyPlan')}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
