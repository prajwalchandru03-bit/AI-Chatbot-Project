import React from 'react';
import { WorkoutCard } from '../workout/WorkoutCard';
import { voiceService } from '../../services/speech';
import { Bot, User, Volume2, AlertOctagon } from 'lucide-react';

export const MessageBubble = ({ message, onWorkoutCompleted, lang = 'en' }) => {
  const isBot = message.role === 'assistant';
  const isEmergency = message.is_emergency;

  const handleSpeak = () => {
    voiceService.speakText(message.content, lang);
  };

  return (
    <div className={`flex items-start space-x-3 ${isBot ? 'justify-start' : 'justify-end'} animate-in fade-in`}>
      {isBot && (
        <div className={`w-9 h-9 rounded-2xl flex items-center justify-center text-white flex-shrink-0 shadow-md ${
          isEmergency ? 'bg-rose-600' : 'bg-blue-600'
        }`}>
          {isEmergency ? <AlertOctagon className="w-5 h-5" /> : <Bot className="w-5 h-5" />}
        </div>
      )}

      <div className={`space-y-3 max-w-[85%] sm:max-w-xl ${isBot ? '' : 'text-right'}`}>
        <div className={`p-4 rounded-3xl text-sm leading-relaxed shadow-sm ${
          isBot
            ? (isEmergency
                ? 'bg-rose-50 dark:bg-rose-950/70 text-rose-950 dark:text-rose-100 border border-rose-300 dark:border-rose-800'
                : 'bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 border border-slate-200 dark:border-slate-700/70')
            : 'bg-blue-600 text-white rounded-br-sm'
        }`}>
          <div className="flex items-start justify-between gap-2">
            <p className="whitespace-pre-wrap">{message.content}</p>
            {isBot && (
              <button
                onClick={handleSpeak}
                title="Read message"
                className="text-slate-400 hover:text-blue-500 transition p-1 flex-shrink-0"
              >
                <Volume2 className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>

        {/* Embedded Workout Plan if present */}
        {message.plan_payload && (
          <div className="w-full text-left pt-1">
            <WorkoutCard
              plan={message.plan_payload}
              workoutId={message.workout_id}
              onWorkoutCompleted={onWorkoutCompleted}
            />
          </div>
        )}
      </div>

      {!isBot && (
        <div className="w-9 h-9 rounded-2xl bg-indigo-600 text-white flex items-center justify-center flex-shrink-0 shadow-md">
          <User className="w-5 h-5" />
        </div>
      )}
    </div>
  );
};
