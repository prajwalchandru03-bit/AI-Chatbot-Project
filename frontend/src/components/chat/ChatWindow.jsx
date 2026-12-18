import React, { useState, useEffect, useRef } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { MessageBubble } from './MessageBubble';
import { QuickReplies } from './QuickReplies';
import { PreWorkoutCheck } from './PreWorkoutCheck';
import { api } from '../../services/api';
import { voiceService } from '../../services/speech';
import { Send, Mic, MicOff, Sparkles, RefreshCw, AlertCircle } from 'lucide-react';

export const ChatWindow = ({ initialPlan, initialWorkoutId }) => {
  const { t, language } = useLanguage();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [showPreCheck, setShowPreCheck] = useState(false);
  const messagesEndRef = useRef(null);

  // Initialize welcome message & plan
  useEffect(() => {
    const welcomeText = language === 'hi'
      ? "नमस्ते! मैं आपका फिटगाइड कोच हूँ। यहाँ आपकी व्यक्तिगत दैनिक व्यायाम योजना है। आप कभी भी मुझसे योजना बदलने को कह सकते हैं!"
      : (language === 'kn'
          ? "ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ ಫಿಟ್‌ಗೈಡ್ ತರಬೇತುದಾರ. ಇಲ್ಲಿದೆ ನಿಮ್ಮ ಇಂದಿನ ವ್ಯಾಯಾಮ ಯೋಜನೆ. ನೀವು ಯಾವಾಗ ಬೇಕಾದರೂ ಬದಲಾವಣೆಗಳನ್ನು ಕೇಳಬಹುದು!"
          : "Hello! I am your FitGuide AI coach. Here is your personalized daily routine. You can adapt it anytime by typing (e.g. 'Only 10 mins', 'My knee hurts') or clicking quick buttons below!");

    const initialMsgs = [
      {
        id: 'init-1',
        role: 'assistant',
        content: welcomeText,
        plan_payload: initialPlan,
        workout_id: initialWorkoutId,
        timestamp: new Date().toISOString()
      }
    ];
    setMessages(initialMsgs);
  }, [initialPlan, initialWorkoutId, language]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSend = async (contentToSend = null) => {
    const text = contentToSend || input;
    if (!text.trim() || loading) return;

    const userMsg = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: text,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMsg]);
    if (!contentToSend) setInput('');
    setLoading(true);

    try {
      const reply = await api.sendMessage(text);
      const botMsg = {
        id: `bot-${Date.now()}`,
        role: 'assistant',
        content: reply.content,
        is_emergency: reply.is_emergency,
        plan_payload: reply.plan_payload,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, botMsg]);
    } catch (err) {
      setMessages(prev => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: "Sorry, I had trouble adapting your plan. Please check your connection or try again.",
          timestamp: new Date().toISOString()
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleQuickAction = async (actionId) => {
    if (loading) return;
    setLoading(true);
    try {
      const reply = await api.quickAdapt(actionId);
      const botMsg = {
        id: `bot-${Date.now()}`,
        role: 'assistant',
        content: reply.content,
        is_emergency: reply.is_emergency,
        plan_payload: reply.plan_payload,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, botMsg]);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleVoiceInput = () => {
    if (!voiceService.isSupported()) {
      alert("Voice input is not supported in this browser.");
      return;
    }

    if (isRecording) {
      setIsRecording(false);
      return;
    }

    setIsRecording(true);
    voiceService.createRecognizer(
      language,
      (text) => {
        setInput(text);
        setIsRecording(false);
        handleSend(text);
      },
      () => setIsRecording(false),
      () => setIsRecording(false)
    )?.start();
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-6 flex flex-col h-[calc(100vh-8rem)]">
      
      {/* Top Banner & Pre-Workout Check Trigger */}
      <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
        <div>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white flex items-center space-x-2">
            <Sparkles className="w-5 h-5 text-blue-600" />
            <span>{t('chatTitle')}</span>
          </h2>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Adapts dynamically to time, joint pain, stress & recovery
          </span>
        </div>

        <button
          onClick={() => setShowPreCheck(true)}
          className="px-3.5 py-1.5 rounded-xl bg-blue-50 dark:bg-blue-950/60 border border-blue-200 dark:border-blue-900 text-blue-700 dark:text-blue-300 text-xs font-bold hover:bg-blue-100 transition shadow-sm"
        >
          {t('preCheckTitle')}
        </button>
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto py-5 space-y-5 pr-1">
        {messages.map(msg => (
          <MessageBubble
            key={msg.id}
            message={msg}
            onWorkoutCompleted={() => {}}
            lang={language}
          />
        ))}

        {loading && (
          <div className="flex items-center space-x-2 text-slate-400 text-xs py-2 animate-pulse">
            <RefreshCw className="w-4 h-4 animate-spin text-blue-600" />
            <span>FitGuide is evaluating clinical safety & updating your plan...</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Quick Action Chips */}
      <div className="pt-2">
        <QuickReplies onSelectAction={handleQuickAction} disabled={loading} />
      </div>

      {/* Message Input Box */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="pt-2 flex items-center space-x-2"
      >
        <div className="relative flex-1">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t('chatPlaceholder')}
            disabled={loading}
            className="w-full py-3.5 pl-4 pr-12 rounded-2xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm"
          />
          <button
            type="button"
            onClick={handleVoiceInput}
            title={t('voiceInput')}
            className={`absolute right-2.5 top-2.5 p-2 rounded-xl transition-all ${
              isRecording 
                ? 'bg-rose-500 text-white animate-pulse' 
                : 'text-slate-400 hover:text-slate-600 dark:hover:text-slate-200'
            }`}
          >
            {isRecording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>
        </div>

        <button
          type="submit"
          disabled={!input.trim() || loading}
          className="p-3.5 bg-blue-600 hover:bg-blue-700 text-white rounded-2xl shadow-md shadow-blue-600/30 transition disabled:opacity-50"
        >
          <Send className="w-5 h-5" />
        </button>
      </form>

      {/* Pre-Workout Modal */}
      {showPreCheck && (
        <PreWorkoutCheck
          onClose={() => setShowPreCheck(false)}
          onCheckCompleted={(res) => {
            if (res.plan) {
              setMessages(prev => [
                ...prev,
                {
                  id: `pre-${Date.now()}`,
                  role: 'assistant',
                  content: res.message,
                  plan_payload: res.plan,
                  timestamp: new Date().toISOString()
                }
              ]);
            } else if (res.message) {
              setMessages(prev => [
                ...prev,
                {
                  id: `pre-${Date.now()}`,
                  role: 'assistant',
                  content: res.message,
                  is_emergency: res.status === 'emergency_halt',
                  timestamp: new Date().toISOString()
                }
              ]);
            }
          }}
        />
      )}
    </div>
  );
};
