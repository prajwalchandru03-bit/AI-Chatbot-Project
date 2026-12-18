import React, { useState, useEffect } from 'react';
import { useLanguage } from '../../context/LanguageContext';
import { api } from '../../services/api';
import { voiceService } from '../../services/speech';
import { FamilyMemberCard } from './FamilyMemberCard';
import { FamilyWorkoutModal } from './FamilyWorkoutModal';
import { FamilyPlanCard } from './FamilyPlanCard';
import { 
  Users, UserPlus, Sparkles, ShieldCheck, 
  Mic, MicOff, AlertCircle, HeartHandshake 
} from 'lucide-react';

export const FamilyView = () => {
  const { t, language } = useLanguage();
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingMember, setEditingMember] = useState(null);
  const [showWorkoutModal, setShowWorkoutModal] = useState(false);
  const [generatingPlan, setGeneratingPlan] = useState(false);
  const [activeFamilyPlan, setActiveFamilyPlan] = useState(null);

  // Form state
  const [name, setName] = useState('');
  const [age, setAge] = useState(25);
  const [sex, setSex] = useState('prefer_not_to_say');
  const [activityLevel, setActivityLevel] = useState('light');
  const [healthText, setHealthText] = useState('');
  const [doctorClearance, setDoctorClearance] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');

  const loadMembers = async () => {
    try {
      const data = await api.getFamilyMembers();
      setMembers(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMembers();
  }, []);

  const openAddModal = () => {
    setEditingMember(null);
    setName('');
    setAge(25);
    setSex('prefer_not_to_say');
    setActivityLevel('light');
    setHealthText('');
    setDoctorClearance(false);
    setErrorMsg('');
    setShowAddModal(true);
  };

  const openEditModal = (member) => {
    setEditingMember(member);
    setName(member.name);
    setAge(member.age);
    setSex(member.sex || 'prefer_not_to_say');
    setActivityLevel(member.activity_level || 'light');
    setHealthText(member.raw_health_text || '');
    setDoctorClearance(member.doctor_clearance_confirmed || false);
    setErrorMsg('');
    setShowAddModal(true);
  };

  const handleDeleteMember = async (id, memberName) => {
    if (!window.confirm(`Permanently delete all health notes and profile data for ${memberName}?`)) return;
    try {
      await api.deleteFamilyMember(id);
      loadMembers();
    } catch (e) {
      alert("Failed to delete member");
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
        setHealthText(prev => prev ? `${prev} ${text}` : text);
        setIsRecording(false);
      },
      () => setIsRecording(false),
      () => setIsRecording(false)
    )?.start();
  };

  const handleSaveMember = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg('');

    try {
      const payload = {
        name: name.trim(),
        age: parseInt(age, 10),
        sex,
        activity_level: activityLevel,
        raw_health_text: healthText.trim() || 'none',
        doctor_clearance_confirmed: doctorClearance
      };

      if (editingMember) {
        await api.updateFamilyMember(editingMember.id, payload);
      } else {
        await api.addFamilyMember(payload);
      }
      setShowAddModal(false);
      loadMembers();
    } catch (err) {
      setErrorMsg(err.message || "Failed to save family member.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleGenerateFamilyPlan = async (selectedIds, duration) => {
    setGeneratingPlan(true);
    try {
      const plan = await api.generateFamilyPlan(selectedIds, duration);
      setActiveFamilyPlan(plan);
      setShowWorkoutModal(false);
    } catch (err) {
      alert(err.message || "Failed to generate family plan.");
    } finally {
      setGeneratingPlan(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 space-y-8 animate-in fade-in">
      
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-6">
        <div>
          <div className="flex items-center space-x-2.5">
            <div className="w-10 h-10 rounded-2xl bg-indigo-600 text-white flex items-center justify-center shadow-md">
              <Users className="w-6 h-6" />
            </div>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-white">
              {t('familyTitle')}
            </h2>
          </div>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1 max-w-xl">
            {t('familySubtitle')}
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => setShowWorkoutModal(true)}
            disabled={members.length === 0}
            className="flex items-center space-x-2 px-4 py-3 rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white font-bold text-sm shadow-lg shadow-indigo-600/25 transition disabled:opacity-50"
          >
            <Sparkles className="w-4 h-4" />
            <span>{t('startFamilyWorkout')}</span>
          </button>

          <button
            onClick={openAddModal}
            disabled={members.length >= 8}
            className="flex items-center space-x-2 px-4 py-3 rounded-2xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 font-bold text-sm hover:bg-slate-50 transition shadow-sm disabled:opacity-50"
          >
            <UserPlus className="w-4 h-4 text-indigo-600" />
            <span>{t('addMember')}</span>
          </button>
        </div>
      </div>

      {/* Member Count & Capacity Bar */}
      <div className="flex items-center justify-between text-xs text-slate-500 px-1">
        <span>Family Members Registered: <b>{members.length} of 8</b></span>
        {members.length >= 8 && (
          <span className="text-amber-600 font-semibold">{t('maxMembersReached')}</span>
        )}
      </div>

      {/* Active Shared Plan Card */}
      {activeFamilyPlan && (
        <FamilyPlanCard
          plan={activeFamilyPlan}
          onPlanCompleted={() => {}}
        />
      )}

      {/* Members Grid */}
      {loading ? (
        <div className="p-12 text-center text-slate-400">Loading family members...</div>
      ) : members.length === 0 ? (
        <div className="p-12 rounded-3xl bg-slate-50 dark:bg-slate-900/50 border border-dashed border-slate-300 dark:border-slate-800 text-center space-y-4">
          <HeartHandshake className="w-12 h-12 text-indigo-500 mx-auto" />
          <h3 className="font-bold text-lg text-slate-800 dark:text-slate-200">No family members added yet</h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto">
            Add children, parents, or grandparents under your account to get synchronized, level-appropriate group workouts.
          </p>
          <button
            onClick={openAddModal}
            className="px-5 py-2.5 bg-indigo-600 text-white font-bold text-xs rounded-xl shadow-md"
          >
            + Add First Family Member
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {members.map(member => (
            <FamilyMemberCard
              key={member.id}
              member={member}
              onEdit={openEditModal}
              onDelete={handleDeleteMember}
            />
          ))}
        </div>
      )}

      {/* Add / Edit Member Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 sm:p-8 max-w-lg w-full shadow-2xl animate-in zoom-in-95 duration-200">
            
            <h3 className="text-xl font-bold text-slate-900 dark:text-white mb-1">
              {editingMember ? t('editMember') : t('addMember')}
            </h3>
            <p className="text-xs text-slate-500 mb-5">
              Personalized for children, adults, and seniors with free-text health descriptions
            </p>

            {errorMsg && (
              <div className="mb-4 p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 text-rose-700 text-xs">
                {errorMsg}
              </div>
            )}

            <form onSubmit={handleSaveMember} className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div className="col-span-2">
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                    Full Name *
                  </label>
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g. Leo, Grandma Alice"
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                    Age *
                  </label>
                  <input
                    type="number"
                    min="5"
                    max="120"
                    required
                    value={age}
                    onChange={(e) => setAge(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
                  />
                  <span className="text-[10px] text-slate-400 mt-0.5 block">
                    {age < 18 ? "Child (Play-based)" : (age >= 65 ? "Senior (Balance & chair)" : "Adult standard")}
                  </span>
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                    Sex (Optional)
                  </label>
                  <select
                    value={sex}
                    onChange={(e) => setSex(e.target.value)}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
                  >
                    <option value="prefer_not_to_say">Prefer not to say</option>
                    <option value="female">Female</option>
                    <option value="male">Male</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">
                  Activity Level
                </label>
                <select
                  value={activityLevel}
                  onChange={(e) => setActivityLevel(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-sm"
                >
                  <option value="sedentary">Sedentary</option>
                  <option value="light">Light Activity</option>
                  <option value="moderate">Moderate Activity</option>
                  <option value="active">Active</option>
                </select>
              </div>

              {/* Free-Text Health Question */}
              <div className="space-y-1">
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                  {t('healthQuestionLabel')}
                </label>
                <div className="relative">
                  <textarea
                    rows="3"
                    value={healthText}
                    onChange={(e) => setHealthText(e.target.value)}
                    placeholder="e.g. Mild knee stiffness, doctor advised avoiding heavy jumping... or 'none'"
                    className="w-full p-3 pr-10 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white text-xs leading-relaxed"
                  />
                  <button
                    type="button"
                    onClick={handleVoiceInput}
                    title="Voice Input"
                    className={`absolute right-2.5 bottom-3 p-1.5 rounded-lg transition ${
                      isRecording ? 'bg-rose-500 text-white animate-pulse' : 'text-slate-400 hover:text-slate-600'
                    }`}
                  >
                    {isRecording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {/* Clearance Checkbox */}
              <div>
                <label className="flex items-start space-x-2 cursor-pointer p-2 rounded-xl bg-slate-50 dark:bg-slate-800 text-xs">
                  <input
                    type="checkbox"
                    checked={doctorClearance}
                    onChange={(e) => setDoctorClearance(e.target.checked)}
                    className="w-4 h-4 mt-0.5 rounded text-indigo-600"
                  />
                  <span className="text-slate-700 dark:text-slate-300">
                    {t('doctorClearanceConfirmed')} (Required for high-risk conditions/surgery)
                  </span>
                </label>
              </div>

              <div className="flex space-x-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="flex-1 py-3 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="flex-1 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs shadow-md disabled:opacity-50"
                >
                  {submitting ? "Analyzing..." : "Save Member"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Start Workout Selector Modal */}
      {showWorkoutModal && (
        <FamilyWorkoutModal
          members={members}
          onGenerate={handleGenerateFamilyPlan}
          onClose={() => setShowWorkoutModal(false)}
          loading={generatingPlan}
        />
      )}
    </div>
  );
};
