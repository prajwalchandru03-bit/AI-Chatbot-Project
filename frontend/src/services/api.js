const API_BASE = (import.meta.env.VITE_API_BASE_URL || "/api").replace(/\/+$/, "");

function getHeaders() {
  const token = localStorage.getItem("fitguide_token");
  const headers = {
    "Content-Type": "application/json"
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

export const api = {
  // Auth
  register: async (email, password) => {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Registration failed");
    return res.json();
  },

  login: async (email, password) => {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Login failed");
    return res.json();
  },

  getMe: async () => {
    const res = await fetch(`${API_BASE}/auth/me`, {
      headers: getHeaders()
    });
    if (!res.ok) throw new Error("Session expired");
    return res.json();
  },

  deleteMyData: async () => {
    const res = await fetch(`${API_BASE}/auth/delete-me`, {
      method: "DELETE",
      headers: getHeaders()
    });
    if (!res.ok) throw new Error("Failed to delete account data");
    return res.json();
  },

  // Consent
  submitConsent: async (accepted) => {
    const res = await fetch(`${API_BASE}/profile/consent`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ accepted })
    });
    return res.json();
  },

  // Profile
  getProfile: async () => {
    const res = await fetch(`${API_BASE}/profile`, {
      headers: getHeaders()
    });
    return res.json();
  },

  createProfile: async (profileData) => {
    const res = await fetch(`${API_BASE}/profile`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify(profileData)
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Failed to save profile");
    return res.json();
  },

  updateProfile: async (updateData) => {
    const res = await fetch(`${API_BASE}/profile`, {
      method: "PUT",
      headers: getHeaders(),
      body: JSON.stringify(updateData)
    });
    return res.json();
  },

  // Workout
  generateWorkout: async (contextNotes = "") => {
    const res = await fetch(`${API_BASE}/workout/generate?context_notes=${encodeURIComponent(contextNotes)}`, {
      method: "POST",
      headers: getHeaders()
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Failed to generate plan");
    return res.json();
  },

  getTodayWorkout: async () => {
    const res = await fetch(`${API_BASE}/workout/today`, {
      headers: getHeaders()
    });
    return res.json();
  },

  logWorkout: async (workoutId, totalMinutes, userNotes = "", painReported = false, painNotes = "") => {
    const res = await fetch(`${API_BASE}/workout/log`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({
        workout_id: workoutId,
        total_minutes: totalMinutes,
        user_notes: userNotes,
        pain_reported: painReported,
        pain_notes: painNotes
      })
    });
    return res.json();
  },

  submitFeedback: async (workoutId, feedbackRating, userNotes = "") => {
    const res = await fetch(`${API_BASE}/workout/feedback`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ workout_id: workoutId, feedback_rating: feedbackRating, user_notes: userNotes })
    });
    return res.json();
  },

  getWorkoutHistory: async () => {
    const res = await fetch(`${API_BASE}/workout/history`, {
      headers: getHeaders()
    });
    return res.json();
  },

  // Chat & Pre-check
  sendMessage: async (content) => {
    const res = await fetch(`${API_BASE}/chat/message`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ content })
    });
    return res.json();
  },

  quickAdapt: async (action, customNote = "") => {
    const res = await fetch(`${API_BASE}/chat/quick-adapt`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ action, custom_note: customNote })
    });
    return res.json();
  },

  preWorkoutCheck: async (checkData) => {
    const res = await fetch(`${API_BASE}/chat/pre-check`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify(checkData)
    });
    return res.json();
  },

  getChatHistory: async () => {
    const res = await fetch(`${API_BASE}/chat/history`, {
      headers: getHeaders()
    });
    return res.json();
  },

  // Progress
  getProgressStats: async () => {
    const res = await fetch(`${API_BASE}/progress/stats`, {
      headers: getHeaders()
    });
    return res.json();
  },

  // Export PDF
  downloadDoctorSummaryPDF: async () => {
    const res = await fetch(`${API_BASE}/export/doctor-summary`, {
      headers: getHeaders()
    });
    if (!res.ok) throw new Error("Failed to generate PDF");
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `FitGuide_Doctor_Summary_${new Date().toISOString().slice(0, 10)}.pdf`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    a.remove();
  },

  // FEATURE A: Family Mode API
  getFamilyMembers: async () => {
    const res = await fetch(`${API_BASE}/family/members`, {
      headers: getHeaders()
    });
    if (!res.ok) throw new Error("Failed to fetch family members");
    return res.json();
  },

  addFamilyMember: async (memberData) => {
    const res = await fetch(`${API_BASE}/family/members`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify(memberData)
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Failed to add family member");
    return res.json();
  },

  updateFamilyMember: async (memberId, memberData) => {
    const res = await fetch(`${API_BASE}/family/members/${memberId}`, {
      method: "PUT",
      headers: getHeaders(),
      body: JSON.stringify(memberData)
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Failed to update member");
    return res.json();
  },

  deleteFamilyMember: async (memberId) => {
    const res = await fetch(`${API_BASE}/family/members/${memberId}`, {
      method: "DELETE",
      headers: getHeaders()
    });
    if (!res.ok) throw new Error("Failed to delete family member");
    return res.json();
  },

  generateFamilyPlan: async (memberIds, totalMinutes = 15) => {
    const res = await fetch(`${API_BASE}/family/plan`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ member_ids: memberIds, total_minutes: totalMinutes })
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Failed to generate family plan");
    return res.json();
  },

  logSharedFamilyWorkout: async (planTitle, totalMinutes, participatingMemberIds, userNotes = "") => {
    const res = await fetch(`${API_BASE}/family/log-shared`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({
        plan_title: planTitle,
        total_minutes: totalMinutes,
        participating_member_ids: participatingMemberIds,
        user_notes: userNotes
      })
    });
    return res.json();
  },

  // FEATURE B: Weekly Reflection API
  getLatestReflection: async () => {
    const res = await fetch(`${API_BASE}/reflections/latest`, {
      headers: getHeaders()
    });
    return res.json();
  },

  getReflectionHistory: async () => {
    const res = await fetch(`${API_BASE}/reflections/history`, {
      headers: getHeaders()
    });
    return res.json();
  },

  generateWeeklyReflection: async () => {
    const res = await fetch(`${API_BASE}/reflections/generate`, {
      method: "POST",
      headers: getHeaders()
    });
    if (!res.ok) throw new Error("Failed to generate reflection");
    return res.json();
  },

  applyWeeklyAdjustment: async (reflectionId) => {
    const res = await fetch(`${API_BASE}/reflections/apply`, {
      method: "POST",
      headers: getHeaders(),
      body: JSON.stringify({ reflection_id: reflectionId })
    });
    return res.json();
  }
};
