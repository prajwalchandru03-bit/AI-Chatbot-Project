import React, { useState } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { ExerciseItem } from './ExerciseItem';
import { DifficultyRater } from './DifficultyRater';
import { PoseDetector } from './PoseDetector';
import { api } from '../../services/api';
import { 
  Flame, Clock, ShieldAlert, CheckCircle2, 
  ChevronRight, Sparkles, Video, AlertTriangle 
} from 'lucide-react';

export const WorkoutCard = ({ plan, workoutId, onWorkoutCompleted }) => {
  const { t, language } = useLanguage();
  const [completedItems, setCompletedItems] = useState({});
  const [isDone, setIsDone] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [showPoseTracker, setShowPoseTracker] = useState(false);

  if (!plan) return null;

  const totalExercises = (plan.warmup?.length || 0) + (plan.main_set?.length || 0) + (plan.cooldown?.length || 0);
  const completedCount = Object.values(completedItems).filter(Boolean).length;
  const progressPercent = totalExercises > 0 ? Math.round((completedCount / totalExercises) * 100) : 0;

  const toggleItem = (key) => {
    setCompletedItems(prev => ({
      ...prev,
      [key]: !prev[key]
    }));
  };

  const handleCompleteWorkout = async () => {
    setSubmitting(true);
    try {
      if (workoutId) {
        await api.logWorkout(workoutId, plan.total_minutes || 20);
      }
      setIsDone(true);
      if (onWorkoutCompleted) onWorkoutCompleted();
    } catch (e) {
      console.error(e);
    } finally {
      setSubmitting(false);
    }
  };

  const intensityBadgeColor = {
    low: "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800",
    moderate: "bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300 border-blue-200 dark:border-blue-800",
    high: "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 border-amber-200 dark:border-amber-800"
  }[plan.intensity] || "bg-blue-100 text-blue-800";

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-5 sm:p-7 shadow-xl space-y-6 animate-in fade-in">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
        <div>
          <span className={`text-xs uppercase font-extrabold px-3 py-1 rounded-full border ${intensityBadgeColor}`}>
            {plan.intensity} Intensity
          </span>
          <h3 className="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-2">
            {plan.title}
          </h3>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-1.5 px-3 py-1.5 bg-slate-100 dark:bg-slate-800 rounded-xl text-xs font-bold text-slate-700 dark:text-slate-300">
            <Clock className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <span>{plan.total_minutes} Mins</span>
          </div>

          <button
            onClick={() => setShowPoseTracker(!showPoseTracker)}
            className={`p-2 rounded-xl text-xs font-bold border transition flex items-center space-x-1 ${
              showPoseTracker 
                ? 'bg-blue-600 text-white border-blue-600' 
                : 'bg-slate-100 dark:bg-slate-800 border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200'
            }`}
          >
            <Video className="w-4 h-4" />
            <span className="hidden sm:inline">{showPoseTracker ? "Hide Camera" : "Pose Camera"}</span>
          </button>
        </div>
      </div>

      {/* Optional Pose Tracker */}
      {showPoseTracker && (
        <PoseDetector exerciseName={plan.main_set?.[0]?.name || "Squats / Mobility"} />
      )}

      {/* Progress Bar */}
      <div>
        <div className="flex justify-between text-xs font-semibold text-slate-500 mb-1.5">
          <span>Session Progress</span>
          <span>{completedCount} of {totalExercises} Completed ({progressPercent}%)</span>
        </div>
        <div className="w-full h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
          <div 
            className="h-full bg-gradient-to-r from-blue-500 to-emerald-500 transition-all duration-300"
            style={{ width: `${progressPercent}%` }}
          />
        </div>
      </div>

      {/* Phase 1: Warmup */}
      {plan.warmup?.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center space-x-2 text-sm font-extrabold text-blue-600 dark:text-blue-400 uppercase tracking-wider">
            <Sparkles className="w-4 h-4" />
            <span>{t('warmup')}</span>
          </div>
          <div className="space-y-2.5">
            {plan.warmup.map((item, idx) => (
              <ExerciseItem
                key={`w-${idx}`}
                item={item}
                isCompleted={!!completedItems[`w-${idx}`]}
                onToggleComplete={() => toggleItem(`w-${idx}`)}
                lang={language}
              />
            ))}
          </div>
        </div>
      )}

      {/* Phase 2: Main Set */}
      {plan.main_set?.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center space-x-2 text-sm font-extrabold text-emerald-600 dark:text-emerald-400 uppercase tracking-wider">
            <Flame className="w-4 h-4" />
            <span>{t('mainSet')}</span>
          </div>
          <div className="space-y-2.5">
            {plan.main_set.map((item, idx) => (
              <ExerciseItem
                key={`m-${idx}`}
                item={item}
                isCompleted={!!completedItems[`m-${idx}`]}
                onToggleComplete={() => toggleItem(`m-${idx}`)}
                lang={language}
              />
            ))}
          </div>
        </div>
      )}

      {/* Phase 3: Cooldown */}
      {plan.cooldown?.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center space-x-2 text-sm font-extrabold text-indigo-600 dark:text-indigo-400 uppercase tracking-wider">
            <Clock className="w-4 h-4" />
            <span>{t('cooldown')}</span>
          </div>
          <div className="space-y-2.5">
            {plan.cooldown.map((item, idx) => (
              <ExerciseItem
                key={`c-${idx}`}
                item={item}
                isCompleted={!!completedItems[`c-${idx}`]}
                onToggleComplete={() => toggleItem(`c-${idx}`)}
                lang={language}
              />
            ))}
          </div>
        </div>
      )}

      {/* Condition Safety Tips */}
      {plan.condition_tips?.length > 0 && (
        <div className="p-4 rounded-2xl bg-blue-50/80 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900/60 space-y-1.5">
          <div className="flex items-center space-x-2 text-xs font-bold text-blue-900 dark:text-blue-200 uppercase">
            <Sparkles className="w-4 h-4 text-blue-600" />
            <span>{t('conditionTips')}</span>
          </div>
          <ul className="text-xs text-blue-950 dark:text-blue-300 space-y-1 list-disc list-inside">
            {plan.condition_tips.map((tip, idx) => (
              <li key={idx}>{tip}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Stop If Warnings */}
      {plan.stop_if?.length > 0 && (
        <div className="p-4 rounded-2xl bg-rose-50/80 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/60 space-y-1.5">
          <div className="flex items-center space-x-2 text-xs font-bold text-rose-900 dark:text-rose-200 uppercase">
            <AlertTriangle className="w-4 h-4 text-rose-600" />
            <span>{t('stopIf')}</span>
          </div>
          <ul className="text-xs text-rose-950 dark:text-rose-300 space-y-1 list-disc list-inside">
            {plan.stop_if.map((sign, idx) => (
              <li key={idx}>{sign}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Completion & Adaptive Rater */}
      {!isDone ? (
        <button
          onClick={handleCompleteWorkout}
          disabled={submitting}
          className="w-full py-4 rounded-2xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-base shadow-lg shadow-emerald-600/30 transition-all flex items-center justify-center space-x-2 disabled:opacity-50"
        >
          <CheckCircle2 className="w-5 h-5" />
          <span>{submitting ? "Recording Progress..." : t('markCompleted')}</span>
        </button>
      ) : (
        <div className="space-y-4 pt-2">
          <div className="p-3 bg-emerald-500 text-white font-bold rounded-2xl text-center text-sm shadow-md">
            🎉 {t('completedBadge')}
          </div>
          {workoutId && <DifficultyRater workoutId={workoutId} />}
        </div>
      )}
    </div>
  );
};
