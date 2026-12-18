import React, { useState } from 'react';
import { voiceService } from '../../services/speech';
import { Check, ChevronDown, ChevronUp, Volume2, HelpCircle } from 'lucide-react';

export const ExerciseItem = ({ item, isCompleted, onToggleComplete, lang = 'en' }) => {
  const [showMod, setShowMod] = useState(false);

  const handleSpeak = (e) => {
    e.stopPropagation();
    const textToSpeak = `${item.name}. ${item.duration_or_reps}. ${item.how_to}`;
    voiceService.speakText(textToSpeak, lang);
  };

  return (
    <div className={`p-4 rounded-2xl border transition-all ${
      isCompleted
        ? 'bg-emerald-50/70 border-emerald-300 dark:bg-emerald-950/20 dark:border-emerald-800/60'
        : 'bg-white dark:bg-slate-800/80 border-slate-200 dark:border-slate-700/80 hover:shadow-md'
    }`}>
      <div className="flex items-start justify-between">
        
        {/* Checkbox & Details */}
        <div className="flex items-start space-x-3 flex-1 cursor-pointer" onClick={onToggleComplete}>
          <div className={`w-6 h-6 mt-0.5 rounded-lg border-2 flex items-center justify-center transition-all ${
            isCompleted
              ? 'bg-emerald-500 border-emerald-500 text-white'
              : 'border-slate-300 dark:border-slate-600 hover:border-emerald-500'
          }`}>
            {isCompleted && <Check className="w-4 h-4 stroke-[3]" />}
          </div>

          <div className="flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h4 className={`text-sm sm:text-base font-bold ${
                isCompleted 
                  ? 'line-through text-slate-400 dark:text-slate-500' 
                  : 'text-slate-900 dark:text-white'
              }`}>
                {item.name}
              </h4>
              <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-blue-100 text-blue-800 dark:bg-blue-900/50 dark:text-blue-300">
                {item.duration_or_reps}
              </span>
            </div>

            <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">
              {item.how_to}
            </p>
          </div>
        </div>

        {/* Audio / Mod controls */}
        <div className="flex items-center space-x-1 ml-2">
          <button
            type="button"
            onClick={handleSpeak}
            title="Read exercise aloud"
            className="p-1.5 rounded-lg text-slate-400 hover:text-blue-600 hover:bg-blue-50 dark:hover:bg-slate-700 transition"
          >
            <Volume2 className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setShowMod(!showMod)}
            title="Show modifications"
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 transition"
          >
            {showMod ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {/* Modifications Drawer */}
      {showMod && (
        <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-700/60 grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
          <div className="p-2.5 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/40 text-amber-900 dark:text-amber-200">
            <span className="font-bold block mb-0.5">Need it easier?</span>
            <span>{item.modification_if_hard || "Reduce tempo or range of motion."}</span>
          </div>
          <div className="p-2.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900/40 text-emerald-900 dark:text-emerald-200">
            <span className="font-bold block mb-0.5">Want more challenge?</span>
            <span>{item.modification_if_easy || "Increase reps or hold top position."}</span>
          </div>
        </div>
      )}
    </div>
  );
};
