import React, { useState } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { api } from '../../services/api';
import { voiceService } from '../../services/speech';
import { HeartPulse, Mic, MicOff, ArrowRight, CheckCircle2, AlertTriangle, ShieldCheck } from 'lucide-react';

export const OnboardingWizard = ({ onProfileComplete }) => {
  const { t, language } = useLanguage();
  const [step, setStep] = useState(1);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [safetyAlert, setSafetyAlert] = useState(null);

  const [formData, setFormData] = useState({
    age: 32,
    sex: 'prefer_not_to_say',
    height_cm: 170,
    weight_kg: 68,
    activity_level: 'light',
    primary_goal: 'stay healthy',
    minutes_available: 30,
    equipment: 'none',
    raw_health_text: '',
    doctor_clearance_confirmed: false,
    preferred_language: language
  });

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleVoiceInput = () => {
    if (!voiceService.isSupported()) {
      alert("Voice input is not supported in this browser. Please use Chrome or Edge.");
      return;
    }

    if (isRecording) {
      voiceService.stopSpeaking();
      setIsRecording(false);
      return;
    }

    setIsRecording(true);
    voiceService.createRecognizer(
      language,
      (text) => {
        setFormData(prev => ({
          ...prev,
          raw_health_text: prev.raw_health_text ? `${prev.raw_health_text} ${text}` : text
        }));
        setIsRecording(false);
      },
      (err) => {
        console.warn("Speech error:", err);
        setIsRecording(false);
      },
      () => setIsRecording(false)
    )?.start();
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg('');
    setSafetyAlert(null);

    try {
      const payload = {
        ...formData,
        age: parseInt(formData.age, 10),
        height_cm: formData.height_cm ? parseFloat(formData.height_cm) : null,
        weight_kg: formData.weight_kg ? parseFloat(formData.weight_kg) : null,
        minutes_available: parseInt(formData.minutes_available, 10),
        raw_health_text: formData.raw_health_text.trim() || 'none',
        preferred_language: language
      };

      const result = await api.createProfile(payload);
      
      if (result.safety_status === 'emergency_halt') {
        setSafetyAlert({
          type: 'emergency',
          message: result.safety_message
        });
      } else if (result.safety_status === 'clearance_required') {
        setSafetyAlert({
          type: 'clearance',
          message: result.safety_message
        });
        if (onProfileComplete) onProfileComplete(result);
      } else {
        if (onProfileComplete) onProfileComplete(result);
      }
    } catch (err) {
      setErrorMsg(err.message || 'Failed to submit profile.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-8 animate-in fade-in duration-300">
      
      {/* Header */}
      <div className="text-center mb-8">
        <div className="w-14 h-14 rounded-2xl bg-blue-600 text-white flex items-center justify-center mx-auto mb-4 shadow-lg shadow-blue-500/30">
          <HeartPulse className="w-8 h-8" />
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
          {t('onboardingTitle')}
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400 mt-2">
          Step {step} of 2 • We adapt to children (5-17), adults (18-64), and seniors (65+)
        </p>
      </div>

      {errorMsg && (
        <div className="mb-6 p-4 rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 text-sm flex items-center space-x-2">
          <AlertTriangle className="w-5 h-5 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {safetyAlert && (
        <div className={`mb-6 p-5 rounded-2xl border ${
          safetyAlert.type === 'emergency'
            ? 'bg-rose-50 dark:bg-rose-950/50 border-rose-300 text-rose-900 dark:text-rose-200'
            : 'bg-amber-50 dark:bg-amber-950/50 border-amber-300 text-amber-900 dark:text-amber-200'
        }`}>
          <div className="flex items-start space-x-3">
            <AlertTriangle className="w-6 h-6 flex-shrink-0 mt-0.5 text-rose-600" />
            <div>
              <h4 className="font-bold text-base mb-1">
                {safetyAlert.type === 'emergency' ? 'Important Medical Alert' : 'Physician Clearance Required'}
              </h4>
              <p className="text-sm leading-relaxed">{safetyAlert.message}</p>
            </div>
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 sm:p-8 shadow-xl space-y-6">
        
        {step === 1 ? (
          <div className="space-y-5 animate-in fade-in duration-200">
            <h3 className="text-lg font-bold text-slate-900 dark:text-white border-b border-slate-100 dark:border-slate-800 pb-2">
              Demographics & Goals
            </h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  {t('ageLabel')} *
                </label>
                <input
                  type="number"
                  name="age"
                  min="5"
                  max="120"
                  required
                  value={formData.age}
                  onChange={handleChange}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                />
                <span className="text-xs text-slate-400 mt-1 block">
                  {formData.age < 18 ? "Child / Adolescent (Play-based)" : (formData.age >= 65 ? "Senior (Fall prevention & chair options)" : "Adult standard")}
                </span>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  {t('sexLabel')}
                </label>
                <select
                  name="sex"
                  value={formData.sex}
                  onChange={handleChange}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500"
                >
                  <option value="prefer_not_to_say">Prefer not to say</option>
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  {t('heightLabel')}
                </label>
                <input
                  type="number"
                  name="height_cm"
                  placeholder="e.g. 172"
                  value={formData.height_cm}
                  onChange={handleChange}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  {t('weightLabel')}
                </label>
                <input
                  type="number"
                  name="weight_kg"
                  placeholder="e.g. 70"
                  value={formData.weight_kg}
                  onChange={handleChange}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  {t('activityLabel')}
                </label>
                <select
                  name="activity_level"
                  value={formData.activity_level}
                  onChange={handleChange}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                >
                  <option value="sedentary">Sedentary (Little or no exercise)</option>
                  <option value="light">Light (1-2 days/week)</option>
                  <option value="moderate">Moderate (3-5 days/week)</option>
                  <option value="active">Active (6-7 days/week)</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  {t('goalLabel')}
                </label>
                <select
                  name="primary_goal"
                  value={formData.primary_goal}
                  onChange={handleChange}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                >
                  <option value="stay healthy">Stay Healthy & Active</option>
                  <option value="lose weight">Lose Weight</option>
                  <option value="build strength">Build Strength</option>
                  <option value="improve flexibility">Improve Flexibility & Mobility</option>
                  <option value="reduce stress">Reduce Stress & Calm Mind</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  {t('minutesLabel')}
                </label>
                <select
                  name="minutes_available"
                  value={formData.minutes_available}
                  onChange={handleChange}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                >
                  <option value="10">10 Minutes (Quick)</option>
                  <option value="15">15 Minutes</option>
                  <option value="20">20 Minutes</option>
                  <option value="30">30 Minutes (Recommended)</option>
                  <option value="45">45 Minutes</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                  {t('equipmentLabel')}
                </label>
                <select
                  name="equipment"
                  value={formData.equipment}
                  onChange={handleChange}
                  className="w-full px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white"
                >
                  <option value="none">None (Bodyweight & Chair only)</option>
                  <option value="home">Home (Bands, light dumbbells, mat)</option>
                  <option value="gym">Full Gym Access</option>
                </select>
              </div>
            </div>

            <button
              type="button"
              onClick={() => setStep(2)}
              className="w-full mt-4 py-3.5 px-6 rounded-2xl bg-blue-600 hover:bg-blue-700 text-white font-bold flex items-center justify-center space-x-2 shadow-lg shadow-blue-600/30 transition-all"
            >
              <span>Next: Health & Safety Information</span>
              <ArrowRight className="w-5 h-5" />
            </button>
          </div>
        ) : (
          <div className="space-y-6 animate-in fade-in duration-200">
            <div className="border-b border-slate-100 dark:border-slate-800 pb-3 flex items-center justify-between">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                Step 2: Free-Text Health Information
              </h3>
              <button
                type="button"
                onClick={() => setStep(1)}
                className="text-xs text-blue-600 dark:text-blue-400 font-medium hover:underline"
              >
                ← Edit Demographics
              </button>
            </div>

            {/* Free Text Health Box */}
            <div className="space-y-2">
              <label className="block text-sm font-bold text-slate-800 dark:text-slate-200">
                {t('healthQuestionLabel')}
              </label>
              
              <div className="relative">
                <textarea
                  name="raw_health_text"
                  rows="4"
                  value={formData.raw_health_text}
                  onChange={handleChange}
                  placeholder={t('healthQuestionPlaceholder')}
                  className="w-full p-4 pr-12 rounded-2xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500 leading-relaxed text-sm"
                />
                <button
                  type="button"
                  onClick={handleVoiceInput}
                  title="Voice Input"
                  className={`absolute right-3 bottom-4 p-2 rounded-xl transition-all ${
                    isRecording 
                      ? 'bg-rose-500 text-white animate-pulse' 
                      : 'bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-300'
                  }`}
                >
                  {isRecording ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
                </button>
              </div>

              <p className="text-xs text-slate-500 dark:text-slate-400 flex items-center space-x-1">
                <ShieldCheck className="w-4 h-4 text-emerald-500 flex-shrink-0" />
                <span>
                  No predefined disease lists. Describe your condition freely. FitGuide extracts restrictions safely in code.
                </span>
              </p>
            </div>

            {/* Doctor Clearance Checkbox */}
            <div className="pt-2">
              <label className="flex items-start space-x-3 p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 cursor-pointer">
                <input
                  type="checkbox"
                  name="doctor_clearance_confirmed"
                  checked={formData.doctor_clearance_confirmed}
                  onChange={handleChange}
                  className="w-5 h-5 mt-0.5 rounded text-blue-600 focus:ring-blue-500"
                />
                <div className="text-sm">
                  <span className="font-semibold text-slate-900 dark:text-white">
                    {t('doctorClearanceConfirmed')}
                  </span>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Required if you have severe cardiovascular issues, recent surgery, or high-risk medical diagnoses.
                  </p>
                </div>
              </label>
            </div>

            {/* Submit */}
            <button
              type="submit"
              disabled={submitting}
              className="w-full py-4 px-6 rounded-2xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-base shadow-lg shadow-emerald-600/30 transition-all flex items-center justify-center space-x-2 disabled:opacity-50"
            >
              <span>{submitting ? "Analyzing & Generating Safe Plan..." : t('submitProfile')}</span>
            </button>
          </div>
        )}

      </form>
    </div>
  );
};
