import React from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { Clock, TrendingDown, TrendingUp, ShieldAlert, Sparkles, Monitor } from 'lucide-react';

export const QuickReplies = ({ onSelectAction, disabled }) => {
  const { t } = useLanguage();

  const chips = [
    { id: '10_minutes', label: t('quickReplies').tenMins, icon: Clock, color: 'hover:border-blue-400' },
    { id: 'easier', label: t('quickReplies').easier, icon: TrendingDown, color: 'hover:border-amber-400' },
    { id: 'harder', label: t('quickReplies').harder, icon: TrendingUp, color: 'hover:border-emerald-400' },
    { id: 'knee_pain', label: t('quickReplies').kneePain, icon: ShieldAlert, color: 'hover:border-rose-400' },
    { id: 'stressed', label: t('quickReplies').stressed, icon: Sparkles, color: 'hover:border-purple-400' },
    { id: 'desk_break', label: t('quickReplies').deskBreak, icon: Monitor, color: 'hover:border-indigo-400' },
  ];

  return (
    <div className="flex items-center space-x-2 overflow-x-auto py-2 px-1 scrollbar-none">
      {chips.map(chip => {
        const Icon = chip.icon;
        return (
          <button
            key={chip.id}
            onClick={() => onSelectAction(chip.id)}
            disabled={disabled}
            className={`flex-shrink-0 flex items-center space-x-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 shadow-sm transition-all hover:scale-105 active:scale-95 disabled:opacity-50 ${chip.color}`}
          >
            <Icon className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span>{chip.label}</span>
          </button>
        );
      })}
    </div>
  );
};
