import React, { useState } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { api } from '../../services/api';
import { 
  Users, Clock, AlertTriangle, CheckCircle2, 
  ChevronDown, ChevronUp, Sparkles, Trophy, Award 
} from 'lucide-react';

export const FamilyPlanCard = ({ plan, onPlanCompleted }) => {
  const { t } = useLanguage();
  const [expandedMembers, setExpandedMembers] = useState({});
  const [completed, setCompleted] = useState(false);
  const [logging, setLogging] = useState(false);

  if (!plan) return null;

  const toggleExpand = (id) => {
    setExpandedMembers(prev => ({
      ...prev,
      [id]: !prev[id]
    }));
  };

  const handleMarkDone = async () => {
    setLogging(true);
    try {
      const participatingIds = plan.participating_members.map(p => p.id);
      await api.logSharedFamilyWorkout(plan.title, plan.total_minutes, participatingIds);
      setCompleted(true);
      if (onPlanCompleted) onPlanCompleted();
    } catch (e) {
      console.error(e);
      alert("Failed to record family workout.");
    } finally {
      setLogging(false);
    }
  };

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 sm:p-8 shadow-xl space-y-6 animate-in fade-in">
      
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
        <div>
          <span className="text-xs uppercase font-extrabold px-3 py-1 rounded-full bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
            Shared Family Activity
          </span>
          <h3 className="text-xl sm:text-2xl font-black text-slate-900 dark:text-white mt-2">
            {plan.title}
          </h3>
        </div>

        <div className="flex items-center space-x-2 px-3 py-1.5 bg-slate-100 dark:bg-slate-800 rounded-xl text-xs font-bold text-slate-700 dark:text-slate-300">
          <Clock className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
          <span>{plan.total_minutes} Mins</span>
        </div>
      </div>

      {/* Safety Notice: Excluded Members (if any) */}
      {plan.excluded_members && plan.excluded_members.length > 0 && (
        <div className="p-4 rounded-2xl bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-900 space-y-2">
          <div className="flex items-center space-x-2 text-xs font-bold text-amber-900 dark:text-amber-200 uppercase">
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            <span>{t('excludedNotice')}</span>
          </div>
          {plan.excluded_members.map((ex, i) => (
            <div key={i} className="text-xs text-amber-950 dark:text-amber-300 leading-relaxed pl-2 border-l-2 border-amber-400">
              <span className="font-bold">{ex.name}:</span> {ex.reason}
            </div>
          ))}
        </div>
      )}

      {/* Shared Steps */}
      <div className="space-y-3">
        <h4 className="text-sm font-extrabold text-indigo-700 dark:text-indigo-300 uppercase tracking-wider flex items-center space-x-2">
          <Sparkles className="w-4 h-4" />
          <span>{t('sharedStepsTitle')}</span>
        </h4>
        <div className="space-y-2.5">
          {plan.shared_activity_steps.map((step, idx) => (
            <div key={idx} className="p-4 rounded-2xl bg-indigo-50/50 dark:bg-indigo-950/20 border border-indigo-100 dark:border-indigo-900/40 flex items-start space-x-3 text-sm text-slate-800 dark:text-slate-200">
              <span className="w-6 h-6 rounded-full bg-indigo-600 text-white font-bold text-xs flex items-center justify-center flex-shrink-0 mt-0.5">
                {idx + 1}
              </span>
              <p className="flex-1 leading-relaxed">{step}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Per-Member Versions */}
      <div className="space-y-3 pt-2">
        <h4 className="text-sm font-extrabold text-slate-700 dark:text-slate-300 uppercase tracking-wider flex items-center space-x-2">
          <Users className="w-4 h-4 text-blue-600" />
          <span>{t('perMemberTitle')}</span>
        </h4>

        <div className="space-y-3">
          {plan.per_member_versions.map(mv => {
            const isExpanded = !!expandedMembers[mv.member_id];
            return (
              <div
                key={mv.member_id}
                className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-850 hover:shadow-md transition"
              >
                <div 
                  className="flex items-center justify-between cursor-pointer"
                  onClick={() => toggleExpand(mv.member_id)}
                >
                  <div className="flex items-center space-x-3">
                    <div className="w-8 h-8 rounded-xl bg-blue-100 dark:bg-blue-900/50 text-blue-700 dark:text-blue-300 font-bold text-xs flex items-center justify-center">
                      {mv.member_name.charAt(0)}
                    </div>
                    <div>
                      <h5 className="font-bold text-sm text-slate-900 dark:text-white">
                        {mv.member_name}
                      </h5>
                      <span className="text-xs text-indigo-600 dark:text-indigo-400 font-medium">
                        {mv.role_or_version}
                      </span>
                    </div>
                  </div>
                  <button className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
                    {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  </button>
                </div>

                {isExpanded && (
                  <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800 grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs animate-in fade-in">
                    <div className="p-3 rounded-xl bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/40 text-amber-900 dark:text-amber-200">
                      <span className="font-bold block mb-0.5">Gentler / Rest Option:</span>
                      <span>{mv.easier_option}</span>
                    </div>
                    <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900/40 text-emerald-900 dark:text-emerald-200">
                      <span className="font-bold block mb-0.5">Extra Energy Challenge:</span>
                      <span>{mv.harder_option}</span>
                    </div>
                    {mv.safety_note && (
                      <div className="sm:col-span-2 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                        <span className="font-bold">Safety Note:</span> {mv.safety_note}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Fun Challenge Box */}
      {plan.fun_challenge && (
        <div className="p-4 rounded-2xl bg-gradient-to-r from-purple-500/10 to-indigo-500/10 border border-purple-200 dark:border-purple-900/60 flex items-start space-x-3">
          <Trophy className="w-6 h-6 text-purple-600 flex-shrink-0 mt-0.5" />
          <div className="text-xs">
            <span className="font-bold text-purple-900 dark:text-purple-200 block text-sm mb-0.5">
              {t('familyChallenge')}
            </span>
            <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
              {plan.fun_challenge}
            </p>
          </div>
        </div>
      )}

      {/* Action Button */}
      {!completed ? (
        <button
          onClick={handleMarkDone}
          disabled={logging}
          className="w-full py-4 rounded-2xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-base shadow-lg shadow-indigo-600/30 transition-all flex items-center justify-center space-x-2 disabled:opacity-50"
        >
          <Award className="w-5 h-5" />
          <span>{logging ? "Logging for All Participants..." : t('markDoneTogether')}</span>
        </button>
      ) : (
        <div className="p-4 rounded-2xl bg-emerald-500 text-white font-bold text-center text-sm shadow-md animate-in fade-in flex items-center justify-center space-x-2">
          <CheckCircle2 className="w-5 h-5" />
          <span>🎉 Session Completed! Workouts logged for all family members.</span>
        </div>
      )}
    </div>
  );
};
