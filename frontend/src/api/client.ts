const rawApiUrl = (import.meta.env.VITE_API_URL || "http://localhost:7860").trim().replace(/\/+$/, "");
const API_BASE =
  rawApiUrl.startsWith("http://") || rawApiUrl.startsWith("https://")
    ? rawApiUrl
    : `https://${rawApiUrl}`;

function getToken(): string | null {
  return sessionStorage.getItem("mm_token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  headers.set("X-Requested-With", "XMLHttpRequest");
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data as T;
}

export const api = {
  baseUrl: API_BASE,

  // Auth
  getEventInfo: () =>
    request<{ event_title: string; event_subtitle: string; is_active: boolean; admin_mfa_enabled?: boolean }>("/api/auth/event-info"),

  registerTeam: (body: {
    username: string;
    password: string;
    team_name: string;
    members: string;
    join_code: string;
  }) => request<{ access_token: string; user: any }>("/api/auth/register", { method: "POST", body: JSON.stringify(body) }),

  login: (body: { username: string; password: string; mfa_code?: string }) =>
    request<{ access_token: string; user: any }>("/api/auth/login", { method: "POST", body: JSON.stringify(body) }),

  getMe: () => request<any>("/api/auth/me"),

  // Team Gameplay
  getCaseboard: () => request<any>("/api/game/caseboard"),

  submitGate: (clueId: string, answers: Record<string, number>) =>
    request<any>(`/api/game/clues/${clueId}/submit-gate`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    }),

  submitMinigame: (
    clueId: string,
    payload: { answers?: Record<string, number>; selected_ids?: string[]; pin?: string }
  ) =>
    request<any>(`/api/game/clues/${clueId}/submit-minigame`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  uploadPhotoProof: (clueId: string, file: File, caption: string) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("caption", caption);
    return request<any>(`/api/game/clues/${clueId}/upload-photo`, {
      method: "POST",
      body: fd,
    });
  },

  submitFinalAccusation: (body: {
    suspect: string;
    weapon: string;
    location: string;
    secret_code: string;
  }) =>
    request<any>("/api/game/final-accusation", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  getLeaderboard: () => request<{ leaderboard: any[] }>("/api/game/leaderboard"),

  getSquads: () => request<{ squads: any[] }>("/api/game/squads"),

  // Admin
  adminOverview: () => request<any>("/api/admin/overview"),

  adminSubmissions: (status?: string) =>
    request<{ submissions: any[] }>(`/api/admin/submissions${status ? `?status=${status}` : ""}`),

  adminReviewSubmission: (submissionId: string, decision: "approved" | "rejected", admin_note: string) =>
    request<any>(`/api/admin/submissions/${submissionId}/review`, {
      method: "POST",
      body: JSON.stringify({ decision, admin_note }),
    }),

  adminListTracks: () => request<{ tracks: any[] }>("/api/admin/tracks"),

  adminCreateTrack: (payload: { name: string; description: string; color: string; is_active?: boolean }) =>
    request<{ track: any }>("/api/admin/tracks", { method: "POST", body: JSON.stringify(payload) }),

  adminUpdateTrack: (
    trackId: string,
    payload: { name?: string; description?: string; color?: string; is_active?: boolean }
  ) => request<{ track: any }>(`/api/admin/tracks/${trackId}`, { method: "PUT", body: JSON.stringify(payload) }),

  adminCloneTrack: (trackId: string, payload: { name: string; description: string; color: string }) =>
    request<{ track: any }>(`/api/admin/tracks/${trackId}/clone`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  adminDeleteTrack: (trackId: string) =>
    request<{ deleted: boolean }>(`/api/admin/tracks/${trackId}`, { method: "DELETE" }),

  adminListClues: (trackId?: string) =>
    request<{ clues: any[] }>(`/api/admin/clues${trackId ? `?track_id=${trackId}` : ""}`),

  adminAssignTeamTrack: (teamId: string, track_id: string) =>
    request<{ team: any; track: any }>(`/api/admin/teams/${teamId}/track`, {
      method: "PATCH",
      body: JSON.stringify({ track_id }),
    }),

  adminCreateClue: (payload: any) =>
    request<{ clue: any }>("/api/admin/clues", { method: "POST", body: JSON.stringify(payload) }),

  adminUpdateClue: (clueId: string, payload: any) =>
    request<{ clue: any }>(`/api/admin/clues/${clueId}`, { method: "PUT", body: JSON.stringify(payload) }),

  adminDeleteClue: (clueId: string) =>
    request<{ deleted: boolean }>(`/api/admin/clues/${clueId}`, { method: "DELETE" }),

  adminUploadAsset: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ url: string }>("/api/admin/upload-asset", { method: "POST", body: fd });
  },

  adminListTeams: () => request<{ teams: any[] }>("/api/admin/teams"),

  adminEliminateTeam: (teamId: string, is_eliminated: boolean) =>
    request<{ team: any }>(`/api/admin/teams/${teamId}/eliminate`, {
      method: "PATCH",
      body: JSON.stringify({ is_eliminated }),
    }),

  adminDeleteTeam: (teamId: string) =>
    request<{ deleted: boolean; team_id: string }>(`/api/admin/teams/${teamId}`, {
      method: "DELETE",
    }),

  adminToggleTeamUnlock: (teamId: string, game_unlocked: boolean) =>
    request<{ team: any }>(`/api/admin/teams/${teamId}/unlock`, {
      method: "PATCH",
      body: JSON.stringify({ game_unlocked }),
    }),

  adminUnlockAllTeams: () =>
    request<{ is_active: boolean; unlocked_teams: number }>("/api/admin/game/unlock-all", {
      method: "POST",
    }),

  adminLockAllTeams: () =>
    request<{ is_active: boolean; locked_teams: number }>("/api/admin/game/lock-all", {
      method: "POST",
    }),

  adminUpdateSettings: (payload: any) =>
    request<{ settings: any }>("/api/admin/settings", { method: "PATCH", body: JSON.stringify(payload) }),

  adminListAccusations: () => request<{ accusations: any[] }>("/api/admin/accusations"),

  adminWorkflowStatus: () => request<{ workflows: any[] }>("/api/admin/workflow-status"),

  adminQuestionBank: () =>
    request<{ trivia: any[]; personalities: any[] }>("/api/admin/question-bank"),

  adminAddBankTrivia: (payload: {
    category: string;
    question: string;
    options: string[];
    correct_index: number;
  }) =>
    request<{ item: any }>("/api/admin/question-bank/trivia", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  adminAddBankPersonality: (payload: { name: string; category: string; image_url: string }) =>
    request<{ item: any }>("/api/admin/question-bank/personality", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
