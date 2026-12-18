import React, { useState, useEffect } from 'react';
import { useAuth } from './context/AuthContext';
import { Navbar } from './components/common/Navbar';
import { Footer } from './components/common/Footer';
import { AuthView } from './components/auth/AuthView';
import { ConsentModal } from './components/onboarding/ConsentModal';
import { OnboardingWizard } from './components/onboarding/OnboardingWizard';
import { ChatWindow } from './components/chat/ChatWindow';
import { ProgressView } from './components/progress/ProgressView';
import { FamilyView } from './components/family/FamilyView';
import { api } from './services/api';

export function App() {
  const { user, token, loading, refreshUser } = useAuth();
  const [currentTab, setCurrentTab] = useState('chat'); // 'chat', 'family', 'progress'
  const [hasProfile, setHasProfile] = useState(false);
  const [profileLoading, setProfileLoading] = useState(true);
  const [activePlan, setActivePlan] = useState(null);
  const [activeWorkoutId, setActiveWorkoutId] = useState(null);

  // Check if user has an existing profile and active plan
  const checkProfileAndPlan = async () => {
    if (!token) {
      setProfileLoading(false);
      return;
    }
    setProfileLoading(true);
    try {
      const pRes = await api.getProfile();
      if (pRes.has_profile) {
        setHasProfile(true);
        // Load today's active plan
        const wRes = await api.getTodayWorkout();
        if (wRes.has_plan) {
          setActivePlan(wRes.workout.plan);
          setActiveWorkoutId(wRes.workout.id);
        } else {
          // Auto-generate fresh daily plan
          const genRes = await api.generateWorkout();
          setActivePlan(genRes.plan);
          setActiveWorkoutId(genRes.workout_id);
        }
      } else {
        setHasProfile(false);
      }
    } catch (e) {
      console.error(e);
      setHasProfile(false);
    } finally {
      setProfileLoading(false);
    }
  };

  useEffect(() => {
    checkProfileAndPlan();
  }, [token]);

  if (loading || (token && profileLoading)) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 text-slate-400 text-sm">
        <div className="flex items-center space-x-2 animate-pulse">
          <div className="w-3 h-3 bg-blue-600 rounded-full animate-bounce" />
          <span>Starting FitGuide Secure Environment...</span>
        </div>
      </div>
    );
  }

  // 1. Not Authenticated
  if (!token || !user) {
    return <AuthView />;
  }

  // 2. Step 1: Medical Consent Required
  if (!user.consent_accepted) {
    return (
      <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex flex-col">
        <Navbar currentTab={currentTab} setCurrentTab={setCurrentTab} />
        <ConsentModal onConsentAccepted={async () => {
          await refreshUser();
          await checkProfileAndPlan();
        }} />
        <Footer />
      </div>
    );
  }

  // 3. Step 2 & 3: Onboarding Profile Required
  if (!hasProfile) {
    return (
      <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex flex-col">
        <Navbar currentTab={currentTab} setCurrentTab={setCurrentTab} />
        <main className="flex-1">
          <OnboardingWizard onProfileComplete={async () => {
            await checkProfileAndPlan();
          }} />
        </main>
        <Footer />
      </div>
    );
  }

  // 4. Main App (Chat, Family, Progress Views)
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex flex-col transition-colors">
      <Navbar currentTab={currentTab} setCurrentTab={setCurrentTab} />
      
      <main className="flex-1">
        {currentTab === 'chat' && (
          <ChatWindow
            initialPlan={activePlan}
            initialWorkoutId={activeWorkoutId}
          />
        )}
        {currentTab === 'family' && (
          <FamilyView />
        )}
        {currentTab === 'progress' && (
          <ProgressView />
        )}
      </main>

      <Footer />
    </div>
  );
}

export default App;
