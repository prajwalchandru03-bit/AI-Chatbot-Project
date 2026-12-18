import React from 'react';
import { User, ShieldAlert, CheckCircle2, AlertTriangle, Edit3, Trash2 } from 'lucide-react';

export const FamilyMemberCard = ({ member, onEdit, onDelete }) => {
  const ageGroup = member.age < 18 ? "Child" : (member.age >= 65 ? "Senior" : "Adult");
  const ageBadgeColor = {
    Child: "bg-purple-100 text-purple-800 dark:bg-purple-950/60 dark:text-purple-300 border-purple-200 dark:border-purple-800",
    Adult: "bg-blue-100 text-blue-800 dark:bg-blue-950/60 dark:text-blue-300 border-blue-200 dark:border-blue-800",
    Senior: "bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300 border-amber-200 dark:border-amber-800",
  }[ageGroup];

  const riskBadgeColor = {
    low: "text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 border-emerald-200",
    medium: "text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/40 border-blue-200",
    high: "text-rose-600 dark:text-rose-400 bg-rose-50 dark:bg-rose-950/40 border-rose-200",
    unknown: "text-slate-600 dark:text-slate-400 bg-slate-50 dark:bg-slate-800 border-slate-200",
  }[member.risk_level] || "text-slate-600 bg-slate-50";

  return (
    <div className="p-5 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-md hover:shadow-lg transition-all flex flex-col justify-between space-y-4">
      <div>
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 flex items-center justify-center font-bold text-base shadow-sm">
              {member.name.charAt(0).toUpperCase()}
            </div>
            <div>
              <h4 className="font-bold text-base text-slate-900 dark:text-white">
                {member.name}
              </h4>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                {member.age} yrs • {member.activity_level.charAt(0).toUpperCase() + member.activity_level.slice(1)}
              </span>
            </div>
          </div>

          <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full border ${ageBadgeColor}`}>
            {ageGroup}
          </span>
        </div>

        {/* Health Summary */}
        <div className="mt-3 p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-300">
          <div className="flex items-center justify-between mb-1">
            <span className="font-semibold text-slate-700 dark:text-slate-200">Reported Health:</span>
            <span className={`text-[10px] font-extrabold uppercase px-2 py-0.5 rounded-full border ${riskBadgeColor}`}>
              {member.risk_level} Risk
            </span>
          </div>
          <p className="line-clamp-2 italic text-slate-500 dark:text-slate-400">
            "{member.raw_health_text || 'none'}"
          </p>
        </div>
      </div>

      {/* Action Footer */}
      <div className="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-slate-800 text-xs">
        <span className="text-slate-400">
          Intensity: <b className="text-slate-700 dark:text-slate-200 capitalize">{member.intensity_cap}</b>
        </span>
        <div className="flex items-center space-x-1">
          <button
            onClick={() => onEdit(member)}
            className="p-1.5 rounded-lg text-slate-500 hover:text-indigo-600 hover:bg-indigo-50 dark:hover:bg-slate-800 transition"
            title="Edit Member"
          >
            <Edit3 className="w-4 h-4" />
          </button>
          <button
            onClick={() => onDelete(member.id, member.name)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-slate-800 transition"
            title="Delete Member"
          >
            <Trash2 className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
};
