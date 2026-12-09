import React, { useEffect, useState } from "react";
import {
  Activity,
  ArrowDown,
  ArrowRight,
  Ban,
  Camera,
  CheckCircle2,
  Copy,
  Database,
  Gavel,
  GitBranch,
  Lock,
  Pencil,
  Plus,
  RefreshCw,
  RotateCcw,
  Save,
  Settings,
  Trash2,
  Unlock,
  Upload,
  Users,
  XCircle,
  FilePlus2,
} from "lucide-react";
import { api } from "../api/client";
import type { EventSettings, MinigameType, PhotoSubmission, Track } from "../types";
import { compressImage } from "../utils/compressImage";

type AdminTab = "reviews" | "flow" | "clues" | "teams" | "settings";

export const AdminDashboard: React.FC = () => {
  const [tab, setTab] = useState<AdminTab>("reviews");
  const [overview, setOverview] = useState<any>(null);
  const [submissions, setSubmissions] = useState<PhotoSubmission[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("pending");
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [tracks, setTracks] = useState<Track[]>([]);
  const [selectedTrackId, setSelectedTrackId] = useState<string>("");
  const [showNewTrack, setShowNewTrack] = useState(false);
  const [editingTrackId, setEditingTrackId] = useState<string | null>(null);
  const [newTrackName, setNewTrackName] = useState("");
  const [newTrackDesc, setNewTrackDesc] = useState("");
  const [newTrackColor, setNewTrackColor] = useState("#10B981");
  const [newTrackActive, setNewTrackActive] = useState(true);
  const [editingClueId, setEditingClueId] = useState<string | null>(null);
  const [clues, setClues] = useState<any[]>([]);
  const [teams, setTeams] = useState<any[]>([]);
  const [accusations, setAccusations] = useState<any[]>([]);
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [triviaBank, setTriviaBank] = useState<any[]>([]);
  const [personalitiesBank, setPersonalitiesBank] = useState<any[]>([]);
  const [showTriviaBank, setShowTriviaBank] = useState(false);
  const [showFacesBank, setShowFacesBank] = useState(false);
  const [settingsForm, setSettingsForm] = useState<EventSettings | null>(null);
  const [bannerMsg, setBannerMsg] = useState<string>("");

  // New Clue Form State
  const [showCreate, setShowCreate] = useState(false);
  const [orderIndex, setOrderIndex] = useState(5);
  const [codeName, setCodeName] = useState("CASE FILE #05");
  const [title, setTitle] = useState("");
  const [briefingText, setBriefingText] = useState("");
  const [revealedText, setRevealedText] = useState("");
  const [locationHint, setLocationHint] = useState("");
  const [facultyHint, setFacultyHint] = useState("");
  const [requiresPhoto, setRequiresPhoto] = useState(true);
  const [photoPrompt, setPhotoPrompt] = useState("Upload a team selfie with the physical clue or witness.");
  const [basePoints, setBasePoints] = useState(500);
  const [minPoints, setMinPoints] = useState(100);
  const [decayPerMin, setDecayPerMin] = useState(5);
  const [mgType, setMgType] = useState<MinigameType>("pin_code");
  const [mgTitle, setMgTitle] = useState("");
  const [mgInstructions, setMgInstructions] = useState("");
  // PIN config
  const [secretPin, setSecretPin] = useState("");
  const [pinHint, setPinHint] = useState("");
  // Trivia config
  const [triviaQuestions, setTriviaQuestions] = useState([
    { id: "q1", question: "", options: ["", "", "", ""], correct_index: 0 },
  ]);
  // Photo Match config
  const [photoPromptMg, setPhotoPromptMg] = useState("Select the matching famous personalities:");
  const [photoItems, setPhotoItems] = useState([
    { id: "p1", name: "", image_url: "", is_correct: true },
    { id: "p2", name: "", image_url: "", is_correct: false },
  ]);

  const loadAll = async () => {
    const [ov, subs, tr, cl, tm, acc, wf, bank] = await Promise.all([
      api.adminOverview(),
      api.adminSubmissions(statusFilter === "all" ? undefined : statusFilter),
      api.adminListTracks(),
      api.adminListClues(),
      api.adminListTeams(),
      api.adminListAccusations(),
      api.adminWorkflowStatus(),
      api.adminQuestionBank(),
    ]);
    setOverview(ov);
    setSettingsForm(ov.settings);
    setSubmissions(subs.submissions);
    setTracks(tr.tracks);
    setClues(cl.clues);
    setTeams(tm.teams);
    setAccusations(acc.accusations);
    setWorkflows(wf.workflows);
    setTriviaBank(bank.trivia);
    setPersonalitiesBank(bank.personalities);

    const activeTid =
      selectedTrackId && tr.tracks.some((x: Track) => x.id === selectedTrackId)
        ? selectedTrackId
        : tr.tracks[0]?.id || "";
    if (activeTid !== selectedTrackId) setSelectedTrackId(activeTid);

    const trackCluesCount = cl.clues.filter((c: any) => c.track_id === activeTid).length;
    setOrderIndex(trackCluesCount + 1);
    setCodeName(`CASE FILE #0${trackCluesCount + 1}`);
  };

  useEffect(() => {
    loadAll().catch(() => {});
  }, [statusFilter]);

  useEffect(() => {
    const timer = setInterval(() => {
      api
        .adminSubmissions(statusFilter === "all" ? undefined : statusFilter)
        .then((r) => setSubmissions(r.submissions))
        .catch(() => {});
      api.adminOverview().then(setOverview).catch(() => {});
    }, 10000);
    return () => clearInterval(timer);
  }, [statusFilter]);

  const notify = (msg: string) => {
    setBannerMsg(msg);
    setTimeout(() => setBannerMsg(""), 4000);
  };

  const handleReview = async (id: string, decision: "approved" | "rejected") => {
    try {
      const res = await api.adminReviewSubmission(id, decision, notes[id] || "");
      notify(
        decision === "approved"
          ? `Approved! Awarded +${res.points_awarded} pts & unlocked next clue.`
          : "Photo rejected — team prompted to retake."
      );
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleEliminate = async (teamId: string, eliminate: boolean) => {
    try {
      await api.adminEliminateTeam(teamId, eliminate);
      notify(eliminate ? "Team eliminated from the competition." : "Team reinstated.");
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleDeleteTeam = async (teamId: string, teamName: string) => {
    if (!window.confirm(`Delete squad "${teamName}" permanently? This removes all their progress and photos.`)) {
      return;
    }
    try {
      await api.adminDeleteTeam(teamId);
      notify(`Squad "${teamName}" deleted.`);
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settingsForm) return;
    try {
      await api.adminUpdateSettings(settingsForm);
      notify("Event settings & join code updated!");
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleUploadPersonalityImage = async (idx: number, file: File) => {
    try {
      const optimized = await compressImage(file, 800, 0.8);
      const res = await api.adminUploadAsset(optimized);
      setPhotoItems((prev) => prev.map((it, i) => (i === idx ? { ...it, image_url: res.url } : it)));
      notify("Personality photo uploaded!");
    } catch (err: any) {
      notify(err.message);
    }
  };

  const resetClueForm = (nextOrder?: number) => {
    const ord = nextOrder ?? visibleClues.length + 1;
    setEditingClueId(null);
    setOrderIndex(ord);
    setCodeName(`CASE FILE #0${ord}`);
    setTitle("");
    setBriefingText("");
    setRevealedText("");
    setLocationHint("");
    setFacultyHint("");
    setRequiresPhoto(true);
    setPhotoPrompt("Upload a team selfie with the physical clue or witness.");
    setBasePoints(500);
    setMinPoints(100);
    setDecayPerMin(5);
    setMgType("pin_code");
    setMgTitle("");
    setMgInstructions("");
    setSecretPin("");
    setPinHint("");
    setTriviaQuestions([{ id: "q1", question: "", options: ["", "", "", ""], correct_index: 0 }]);
    setPhotoPromptMg("Select the matching famous personalities:");
    setPhotoItems([
      { id: "p1", name: "", image_url: "", is_correct: true },
      { id: "p2", name: "", image_url: "", is_correct: false },
    ]);
  };

  const handleStartEditClue = (c: any) => {
    setEditingClueId(c.id);
    setOrderIndex(c.order_index);
    setCodeName(c.code_name || "");
    setTitle(c.title || "");
    setBriefingText(c.briefing_text || "");
    setRevealedText(c.revealed_clue_text || "");
    setLocationHint(c.location_hint || "");
    setFacultyHint(c.faculty_contact_hint || "");
    setRequiresPhoto(Boolean(c.requires_photo_proof));
    setPhotoPrompt(c.photo_prompt || "");
    setBasePoints(c.base_points ?? 500);
    setMinPoints(c.min_points ?? 100);
    setDecayPerMin(c.decay_per_min ?? 5);

    const mg = c.minigame;
    if (mg) {
      setMgType(mg.type as MinigameType);
      setMgTitle(mg.title || "");
      setMgInstructions(mg.instructions || "");
      if (mg.type === "pin_code") {
        setSecretPin(mg.config?.secret_pin || "");
        setPinHint(mg.config?.hint || "");
      } else if (mg.type === "trivia") {
        const qs = mg.config?.questions || [];
        setTriviaQuestions(
          qs.length > 0
            ? qs.map((q: any, i: number) => ({
                id: q.id || `q${i + 1}`,
                question: q.question || "",
                options: q.options || ["", "", "", ""],
                correct_index: q.correct_index ?? 0,
              }))
            : [{ id: "q1", question: "", options: ["", "", "", ""], correct_index: 0 }]
        );
      } else if (mg.type === "photo_match") {
        setPhotoPromptMg(mg.config?.prompt || "Select the matching famous personalities:");
        const items = mg.config?.items || [];
        setPhotoItems(
          items.length > 0
            ? items.map((it: any, i: number) => ({
                id: it.id || `p${i + 1}`,
                name: it.name || "",
                image_url: it.image_url || "",
                is_correct: Boolean(it.is_correct),
              }))
            : [{ id: "p1", name: "", image_url: "", is_correct: true }]
        );
      }
    }
    setShowCreate(true);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const handleCreateClue = async (e: React.FormEvent) => {
    e.preventDefault();
    let config: any = {};
    if (mgType === "pin_code") {
      config = { prompt: "Enter Secret PIN / Code:", secret_pin: secretPin, hint: pinHint };
    } else if (mgType === "trivia") {
      config = {
        pass_score: Math.max(1, Math.min(triviaQuestions.length, Math.ceil(triviaQuestions.length * 0.66))),
        questions: triviaQuestions,
      };
    } else if (mgType === "photo_match") {
      config = { prompt: photoPromptMg, items: photoItems };
    }

    const payload = {
      track_id: selectedTrackId || undefined,
      order_index: Number(orderIndex),
      code_name: codeName,
      title,
      briefing_text: briefingText,
      revealed_clue_text: revealedText,
      location_hint: locationHint,
      faculty_contact_hint: facultyHint,
      requires_photo_proof: requiresPhoto,
      photo_prompt: photoPrompt,
      base_points: Number(basePoints),
      min_points: Number(minPoints),
      decay_per_min: Number(decayPerMin),
      minigame: {
        type: mgType,
        title: mgTitle || `${mgType.toUpperCase()} Challenge`,
        instructions: mgInstructions || "Solve this challenge to unseal the clue.",
        config,
      },
    };

    try {
      if (editingClueId) {
        await api.adminUpdateClue(editingClueId, payload);
        notify("Clue & minigame updated!");
      } else {
        await api.adminCreateClue(payload);
        notify("New clue & minigame created!");
      }
      setShowCreate(false);
      resetClueForm();
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleDeleteClue = async (clueId: string) => {
    if (!confirm("Delete this clue and its minigame?")) return;
    try {
      await api.adminDeleteClue(clueId);
      notify("Clue deleted.");
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleCreateTrack = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingTrackId) {
        const res = await api.adminUpdateTrack(editingTrackId, {
          name: newTrackName,
          description: newTrackDesc,
          color: newTrackColor,
          is_active: newTrackActive,
        });
        notify(`Updated workflow track "${res.track.name}"!`);
      } else {
        const res = await api.adminCreateTrack({
          name: newTrackName,
          description: newTrackDesc,
          color: newTrackColor,
          is_active: newTrackActive,
        });
        setSelectedTrackId(res.track.id);
        notify(`Created workflow track "${res.track.name}"!`);
      }
      setEditingTrackId(null);
      setNewTrackName("");
      setNewTrackDesc("");
      setNewTrackActive(true);
      setShowNewTrack(false);
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleStartEditTrack = (tr: Track) => {
    setEditingTrackId(tr.id);
    setNewTrackName(tr.name);
    setNewTrackDesc(tr.description || "");
    setNewTrackColor(tr.color || "#C81D25");
    setNewTrackActive(tr.is_active !== false);
    setShowNewTrack(true);
  };

  const handleCloneTrack = async () => {
    const src = tracks.find((t) => t.id === selectedTrackId);
    if (!src) return;
    const name = prompt(`Name for cloned workflow track (copying clues from ${src.name}):`, `Track ${String.fromCharCode(65 + tracks.length)} — New Trail`);
    if (!name?.trim()) return;
    try {
      const res = await api.adminCloneTrack(src.id, {
        name: name.trim(),
        description: `Cloned from ${src.name} — customize locations & PINs`,
        color: "#38BDF8",
      });
      setSelectedTrackId(res.track.id);
      notify(`Cloned into "${res.track.name}"! Edit its locations & PINs.`);
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleDeleteTrack = async (trackId: string) => {
    if (!confirm("Delete this workflow track and all its clues?")) return;
    try {
      await api.adminDeleteTrack(trackId);
      notify("Workflow track deleted.");
      setSelectedTrackId("");
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleAssignTrack = async (teamId: string, trackId: string) => {
    try {
      const res = await api.adminAssignTeamTrack(teamId, trackId);
      notify(`Reassigned squad to ${res.track.name}.`);
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleUnlockAllTeams = async () => {
    try {
      const res = await api.adminUnlockAllTeams();
      notify(`Main game UNLOCKED for all ${res.unlocked_teams} active squad(s)! Speed timers started.`);
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleLockAllTeams = async () => {
    try {
      const res = await api.adminLockAllTeams();
      notify(`Cases CLOSED for all ${res.locked_teams} squad(s) until you unlock them.`);
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const handleToggleTeamUnlock = async (teamId: string, unlock: boolean) => {
    try {
      await api.adminToggleTeamUnlock(teamId, unlock);
      notify(unlock ? "Cases unlocked for this squad!" : "Cases closed for this squad.");
      await loadAll();
    } catch (err: any) {
      notify(err.message);
    }
  };

  const selectedTrack = tracks.find((t) => t.id === selectedTrackId) || tracks[0];
  const visibleClues = selectedTrack
    ? clues.filter((c) => c.track_id === selectedTrack.id)
    : clues;

  return (
    <div className="space-y-6">
      {/* Main Game Gate Control Banner (Unlock/Lock All Teams) */}
      <div
        className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border p-4 sm:p-5 ${
          settingsForm?.is_active
            ? "border-emerald-500/40 bg-emerald-500/10"
            : "border-[#D4A359]/45 bg-[#D4A359]/10"
        }`}
      >
        <div className="flex items-start gap-3">
          {settingsForm?.is_active ? (
            <Unlock className="mt-0.5 h-5 w-5 shrink-0 text-emerald-400" />
          ) : (
            <Lock className="mt-0.5 h-5 w-5 shrink-0 text-[#D4A359]" />
          )}
          <div>
            <div className="font-mono-case text-xs font-bold uppercase tracking-wider text-white">
              {settingsForm?.is_active
                ? "MAIN GAME LIVE — CASES OPEN FOR ALL SQUADS"
                : "EVENT STANDBY — CASES CLOSED FOR PLAYERS"}
            </div>
            <p className="mt-0.5 text-xs text-[#D4C9B8]">
              {settingsForm?.is_active
                ? "Teams can access their clues and submit answers. Lock anytime to pause or seal cases."
                : "Players see 'Cases Sealed' until you click Unlock All Teams below (or unlock an individual squad in the Squads tab)."}
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleUnlockAllTeams}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 font-mono-case text-xs font-bold uppercase text-white transition hover:bg-emerald-500"
          >
            <Unlock className="h-3.5 w-3.5" /> Unlock Game for All Teams
          </button>
          <button
            type="button"
            onClick={handleLockAllTeams}
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#C81D25]/60 bg-[#C81D25]/20 px-4 py-2 font-mono-case text-xs font-bold uppercase text-[#FFD4D6] transition hover:bg-[#C81D25]/35"
          >
            <Lock className="h-3.5 w-3.5" /> Lock All Cases
          </button>
        </div>
      </div>

      {/* Top KPI Bar */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {[
          { label: "Pending Photos", val: overview?.pending_reviews ?? 0, accent: "text-amber-400" },
          { label: "Active Squads", val: overview?.active_teams ?? 0, accent: "text-emerald-400" },
          { label: "Eliminated", val: overview?.eliminated_teams ?? 0, accent: "text-[#FF6B70]" },
          { label: "Total Clues", val: overview?.total_clues ?? 0, accent: "text-[#D4A359]" },
          { label: "Cases Solved", val: overview?.solved_cases ?? 0, accent: "text-white" },
        ].map((k) => (
          <div key={k.label} className="dossier-card rounded-xl p-4">
            <div className="font-mono-case text-[10px] uppercase tracking-wider text-[#9E9688]">
              {k.label}
            </div>
            <div className={`mt-1 font-mono-case text-2xl font-bold ${k.accent}`}>{k.val}</div>
          </div>
        ))}
      </div>

      {bannerMsg && (
        <div className="rounded-xl border border-[#D4A359]/50 bg-[#D4A359]/15 px-4 py-3 text-xs font-medium text-[#F4EFE4]">
          {bannerMsg}
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-3">
        <div className="flex w-full gap-2 overflow-x-auto pb-1 sm:w-auto sm:flex-wrap sm:pb-0">
          {[
            { id: "reviews", label: "Photo Queue", icon: Camera, count: overview?.pending_reviews },
            { id: "flow", label: "Live Team Flow", icon: Activity },
            { id: "clues", label: "Workflow Builder", icon: FilePlus2 },
            { id: "teams", label: "Squads", icon: Users },
            { id: "settings", label: "Settings", icon: Settings },
          ].map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id as AdminTab)}
                className={`inline-flex shrink-0 items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-semibold transition sm:text-sm ${
                  tab === t.id
                    ? "bg-[#C81D25] text-white"
                    : "border border-white/10 bg-white/[0.03] text-[#C8C0B0] hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4" />
                {t.label}
                {t.count ? (
                  <span className="rounded-full bg-amber-400 px-1.5 py-0.5 font-mono-case text-[10px] font-bold text-black">
                    {t.count}
                  </span>
                ) : null}
              </button>
            );
          })}
        </div>
        <button
          onClick={() => loadAll()}
          className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-xs text-[#D4A359] hover:bg-white/10"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Refresh
        </button>
      </div>

      {/* TAB: LIVE TEAM WORKFLOW OUTPUT */}
      {tab === "flow" && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-display text-xl font-bold text-[#F4EFE4]">
                Live Squad Workflow Tracker
              </h3>
              <p className="text-xs text-[#9E9688]">
                Real-time flow view showing exactly where every assigned squad is across each campus trail.
              </p>
            </div>
            <div className="flex flex-wrap gap-2 font-mono-case text-[10px]">
              <span className="rounded border border-sky-500/40 bg-sky-500/15 px-2 py-0.5 text-sky-200">
                Active
              </span>
              <span className="rounded border border-[#D4A359]/50 bg-[#D4A359]/15 px-2 py-0.5 text-[#F4D08C]">
                Awaiting Photo
              </span>
              <span className="rounded border border-amber-500/50 bg-amber-500/20 px-2 py-0.5 text-amber-300">
                Pending Review
              </span>
              <span className="rounded border border-emerald-500/50 bg-emerald-500/15 px-2 py-0.5 text-emerald-300">
                Solved
              </span>
              <span className="rounded border border-[#C81D25]/60 bg-[#C81D25]/20 px-2 py-0.5 text-[#FF8A8E]">
                Eliminated
              </span>
            </div>
          </div>

          {workflows.map((wf) => (
            <div key={wf.track.id} className="dossier-card space-y-4 rounded-2xl p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/10 pb-3">
                <div className="flex items-center gap-2.5">
                  <span
                    className="h-3 w-3 rounded-full"
                    style={{ backgroundColor: wf.track.color || "#C81D25" }}
                  />
                  <h4 className="font-display text-lg font-bold text-white">{wf.track.name}</h4>
                </div>
                <span className="font-mono-case text-xs text-[#9E9688]">{wf.track.description}</span>
              </div>

              {/* Horizontal Flow on Desktop, Stacked Flow on Mobile */}
              <div className="flex flex-col gap-3 lg:flex-row lg:items-stretch lg:overflow-x-auto lg:pb-2">
                {wf.nodes.map((node: any) => (
                  <React.Fragment key={node.clue_id}>
                    <div className="flex min-w-[210px] flex-1 flex-col justify-between rounded-xl border border-white/10 bg-black/40 p-3.5">
                      <div>
                        <div className="flex items-center justify-between font-mono-case text-[10px]">
                          <span className="font-bold text-[#D4A359]">STEP #{node.order_index}</span>
                          <span className="uppercase text-white/40">{node.minigame_type}</span>
                        </div>
                        <div className="mt-1 text-sm font-bold text-[#F4EFE4]">{node.title}</div>
                        <div className="mt-0.5 text-[11px] text-[#9E9688]">{node.location_hint}</div>
                      </div>

                      <div className="mt-3 space-y-1.5 border-t border-white/10 pt-2.5">
                        {node.teams.length === 0 ? (
                          <div className="font-mono-case text-[10px] text-white/25">No squads here</div>
                        ) : (
                          node.teams.map((tm: any) => {
                            const statusCls = tm.is_eliminated
                              ? "border-[#C81D25]/60 bg-[#C81D25]/20 text-[#FF8A8E]"
                              : tm.status === "pending_review"
                                ? "border-amber-500/60 bg-amber-500/20 text-amber-200"
                                : tm.status === "awaiting_photo"
                                  ? "border-[#D4A359]/60 bg-[#D4A359]/15 text-[#F4D08C]"
                                  : tm.status === "rejected"
                                    ? "border-rose-500 bg-rose-500/20 text-rose-200"
                                    : "border-sky-500/40 bg-sky-500/15 text-sky-200";
                            return (
                              <div
                                key={tm.id}
                                className={`flex items-center justify-between rounded-lg border px-2.5 py-1.5 text-xs ${statusCls}`}
                              >
                                <span className="truncate font-semibold">{tm.team_name}</span>
                                <span className="ml-2 shrink-0 font-mono-case text-[10px]">
                                  {tm.total_points}p
                                </span>
                              </div>
                            );
                          })
                        )}
                      </div>
                    </div>
                    <div className="flex items-center justify-center text-[#D4A359]/50">
                      <ArrowDown className="h-4 w-4 lg:hidden" />
                      <ArrowRight className="hidden h-4 w-4 lg:block" />
                    </div>
                  </React.Fragment>
                ))}

                {/* Final Accusation / Solved Node */}
                <div className="dossier-card-crimson flex min-w-[210px] flex-1 flex-col justify-between rounded-xl p-3.5">
                  <div>
                    <div className="font-mono-case text-[10px] font-bold text-[#D4A359]">FINALE</div>
                    <div className="mt-1 text-sm font-bold text-white">Final Accusation</div>
                  </div>
                  <div className="mt-3 space-y-1.5 border-t border-white/10 pt-2.5">
                    {wf.final_stage_teams.map((tm: any) => (
                      <div
                        key={tm.id}
                        className="flex items-center justify-between rounded-lg border border-[#D4A359]/50 bg-[#D4A359]/15 px-2.5 py-1.5 text-xs text-[#F4EFE4]"
                      >
                        <span className="truncate font-semibold">{tm.team_name}</span>
                        <span className="font-mono-case text-[10px]">Deducing</span>
                      </div>
                    ))}
                    {wf.solved_teams.map((tm: any) => (
                      <div
                        key={tm.id}
                        className="flex items-center justify-between rounded-lg border border-emerald-500/50 bg-emerald-500/20 px-2.5 py-1.5 text-xs text-emerald-200"
                      >
                        <span className="truncate font-semibold">{tm.team_name}</span>
                        <span className="font-mono-case text-[10px] font-bold">SOLVED</span>
                      </div>
                    ))}
                    {wf.final_stage_teams.length === 0 && wf.solved_teams.length === 0 && (
                      <div className="font-mono-case text-[10px] text-white/30">Awaiting finalists</div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* TAB 1: PHOTO REVIEW QUEUE */}
      {tab === "reviews" && (
        <div className="space-y-4">
          <div className="flex gap-2">
            {["pending", "approved", "rejected", "all"].map((st) => (
              <button
                key={st}
                onClick={() => setStatusFilter(st)}
                className={`rounded-lg px-3 py-1.5 font-mono-case text-xs uppercase ${
                  statusFilter === st
                    ? "border border-[#D4A359] bg-[#D4A359]/20 text-[#F4EFE4]"
                    : "border border-white/10 text-[#9E9688] hover:text-white"
                }`}
              >
                {st}
              </button>
            ))}
          </div>

          {submissions.length === 0 ? (
            <div className="dossier-card rounded-2xl p-10 text-center text-sm text-[#9E9688]">
              No {statusFilter} photo submissions right now.
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {submissions.map((sub) => (
                <div key={sub.id} className="dossier-card overflow-hidden rounded-2xl">
                  <div className="aspect-video w-full bg-black">
                    <img
                      src={sub.image_url}
                      alt="Team proof"
                      className="h-full w-full object-contain"
                    />
                  </div>
                  <div className="space-y-3 p-5">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="font-mono-case text-[11px] font-bold text-[#D4A359]">
                          {sub.clue_code_name} — {sub.clue_title}
                        </div>
                        <h4 className="font-display text-lg font-bold text-white">{sub.team_name}</h4>
                        {sub.team_members && (
                          <p className="text-xs text-[#9E9688]">Members: {sub.team_members}</p>
                        )}
                      </div>
                      <span
                        className={`stamp-badge rounded border px-2 py-0.5 text-[10px] font-bold ${
                          sub.status === "approved"
                            ? "border-emerald-500/50 bg-emerald-500/15 text-emerald-300"
                            : sub.status === "rejected"
                              ? "border-[#C81D25] bg-[#C81D25]/20 text-[#FF8A8E]"
                              : "border-amber-500/60 bg-amber-500/20 text-amber-300"
                        }`}
                      >
                        {sub.status}
                      </span>
                    </div>

                    {sub.clue_photo_prompt && (
                      <div className="rounded-lg border border-[#D4A359]/30 bg-[#D4A359]/10 p-2.5 text-xs text-[#E8DFCA]">
                        <div className="font-mono-case text-[10px] font-bold uppercase text-[#D4A359]">
                          Photo Condition to Verify
                        </div>
                        <p className="mt-0.5">{sub.clue_photo_prompt}</p>
                        {sub.clue_location_hint && (
                          <div className="mt-1 font-mono-case text-[10px] text-[#B8B0A0]">
                            Location: {sub.clue_location_hint}
                          </div>
                        )}
                      </div>
                    )}

                    {sub.caption && (
                      <p className="rounded-lg bg-black/40 p-2.5 text-xs italic text-[#D4C9B8]">
                        "{sub.caption}"
                      </p>
                    )}

                    {sub.status === "pending" ? (
                      <div className="space-y-2.5 pt-1">
                        <input
                          type="text"
                          value={notes[sub.id] || ""}
                          onChange={(e) => setNotes((p) => ({ ...p, [sub.id]: e.target.value }))}
                          placeholder="Optional note (e.g. reason if rejecting)"
                          className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white placeholder:text-white/30"
                        />
                        <div className="grid grid-cols-2 gap-2">
                          <button
                            onClick={() => handleReview(sub.id, "approved")}
                            className="flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 py-2.5 text-xs font-bold text-white transition hover:bg-emerald-500"
                          >
                            <CheckCircle2 className="h-4 w-4" /> Approve & Unlock
                          </button>
                          <button
                            onClick={() => handleReview(sub.id, "rejected")}
                            className="flex items-center justify-center gap-1.5 rounded-xl bg-[#C81D25] py-2.5 text-xs font-bold text-white transition hover:bg-[#A4161A]"
                          >
                            <XCircle className="h-4 w-4" /> Reject
                          </button>
                        </div>
                      </div>
                    ) : (
                      sub.admin_note && (
                        <div className="text-xs text-[#9E9688]">Admin Note: {sub.admin_note}</div>
                      )
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: WORKFLOW TRACKS, CLUES & MINIGAMES STUDIO */}
      {tab === "clues" && (
        <div className="space-y-5">
          {/* Workflow Tracks Bar */}
          <div className="dossier-card space-y-4 rounded-2xl p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 font-mono-case text-[11px] font-bold uppercase text-[#D4A359]">
                  <GitBranch className="h-4 w-4" />
                  Multi-Team Investigation Workflows (Auto Round-Robin on Registration)
                </div>
                <p className="mt-0.5 text-xs text-[#9E9688]">
                  Each track sends squads to different campus locations & clues, all converging to the same Final Accusation.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {selectedTrack && (
                  <>
                    <button
                      type="button"
                      onClick={() => handleStartEditTrack(selectedTrack)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3 py-2 font-mono-case text-xs text-[#E8DFCA] hover:bg-white/10"
                    >
                      <Pencil className="h-3.5 w-3.5" /> Edit Track
                    </button>
                    <button
                      type="button"
                      onClick={handleCloneTrack}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/5 px-3 py-2 font-mono-case text-xs text-[#E8DFCA] hover:bg-white/10"
                    >
                      <Copy className="h-3.5 w-3.5" /> Clone Track
                    </button>
                  </>
                )}
                <button
                  type="button"
                  onClick={() => {
                    setEditingTrackId(null);
                    setNewTrackName("");
                    setNewTrackDesc("");
                    setNewTrackColor("#10B981");
                    setNewTrackActive(true);
                    setShowNewTrack((v) => !v);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#D4A359]/50 bg-[#D4A359]/15 px-3 py-2 font-mono-case text-xs font-bold text-[#F4EFE4] hover:bg-[#D4A359]/25"
                >
                  <Plus className="h-3.5 w-3.5" /> New Track
                </button>
              </div>
            </div>

            {/* Track Pills */}
            <div className="flex flex-wrap gap-2">
              {tracks.map((tr) => {
                const active = selectedTrack?.id === tr.id;
                return (
                  <div
                    key={tr.id}
                    className={`flex items-center gap-2 rounded-xl border px-3.5 py-2 text-xs transition ${
                      active
                        ? "border-white/50 bg-white/15 text-white shadow"
                        : "border-white/10 bg-black/35 text-[#B8B0A0] hover:border-white/25"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedTrackId(tr.id);
                        const cnt = clues.filter((c) => c.track_id === tr.id).length;
                        setOrderIndex(cnt + 1);
                        setCodeName(`CASE FILE #0${cnt + 1}`);
                      }}
                      className="flex items-center gap-2 text-left"
                    >
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: tr.color || "#C81D25" }}
                      />
                      <span className="font-semibold">{tr.name}</span>
                      <span className="font-mono-case text-[10px] text-[#9E9688]">
                        ({tr.clue_count ?? 0} clues • {tr.team_count ?? 0} squads)
                      </span>
                    </button>
                    {tracks.length > 1 && (
                      <button
                        type="button"
                        onClick={() => handleDeleteTrack(tr.id)}
                        title="Delete Track"
                        className="ml-1 text-white/35 hover:text-[#FF6B70]"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                );
              })}
            </div>

            {showNewTrack && (
              <form
                onSubmit={handleCreateTrack}
                className="space-y-3 rounded-xl border border-white/10 bg-black/40 p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono-case text-xs font-bold uppercase text-[#D4A359]">
                    {editingTrackId ? "Edit Workflow Track" : "Create New Workflow Track"}
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      setShowNewTrack(false);
                      setEditingTrackId(null);
                    }}
                    className="text-xs text-[#9E9688] hover:text-white"
                  >
                    Cancel
                  </button>
                </div>
                <div className="grid gap-3 sm:grid-cols-4">
                  <input
                    required
                    value={newTrackName}
                    onChange={(e) => setNewTrackName(e.target.value)}
                    placeholder="Track Name (e.g. Track C — Emerald Trail)"
                    className="rounded-lg border border-white/15 bg-black/60 px-3 py-2 text-xs text-white sm:col-span-2"
                  />
                  <input
                    value={newTrackDesc}
                    onChange={(e) => setNewTrackDesc(e.target.value)}
                    placeholder="Campus Route Summary"
                    className="rounded-lg border border-white/15 bg-black/60 px-3 py-2 text-xs text-white"
                  />
                  <div className="flex items-center gap-2">
                    <input
                      type="color"
                      value={newTrackColor}
                      onChange={(e) => setNewTrackColor(e.target.value)}
                      className="h-9 w-10 cursor-pointer rounded border border-white/15 bg-transparent"
                    />
                    <button
                      type="submit"
                      className="flex-1 rounded-lg bg-[#C81D25] py-2 font-mono-case text-xs font-bold uppercase text-white hover:bg-[#A4161A]"
                    >
                      {editingTrackId ? "Save Track" : "Create"}
                    </button>
                  </div>
                </div>
                <label className="flex items-center gap-2 text-xs text-[#E8DFCA]">
                  <input
                    type="checkbox"
                    checked={newTrackActive}
                    onChange={(e) => setNewTrackActive(e.target.checked)}
                  />
                  Active in auto round-robin assignment for new teams
                </label>
              </form>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="font-display text-xl font-bold text-[#F4EFE4]">
                {selectedTrack ? `${selectedTrack.name} — Workflow` : "Interconnected Case Files"} (
                {visibleClues.length})
              </h3>
              {selectedTrack?.description && (
                <p className="text-xs text-[#9E9688]">{selectedTrack.description}</p>
              )}
            </div>
            <button
              onClick={() => {
                if (showCreate) {
                  setShowCreate(false);
                  resetClueForm();
                } else {
                  resetClueForm();
                  setShowCreate(true);
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#D4A359] px-4 py-2 font-mono-case text-xs font-bold uppercase text-[#090A0F] hover:bg-[#E4B870]"
            >
              <Plus className="h-4 w-4" />{" "}
              {showCreate ? "Close Builder" : `Add Clue to ${selectedTrack?.name || "Track"}`}
            </button>
          </div>

          {showCreate && (
            <form onSubmit={handleCreateClue} className="dossier-card space-y-4 rounded-2xl p-6">
              <div className="flex items-center justify-between">
                <h4 className="font-display text-lg font-bold text-[#D4A359]">
                  {editingClueId ? "Edit Case File & Minigame" : "New Case File Builder"}
                </h4>
                {editingClueId && (
                  <button
                    type="button"
                    onClick={() => {
                      setShowCreate(false);
                      resetClueForm();
                    }}
                    className="text-xs text-[#9E9688] hover:text-white"
                  >
                    Cancel Edit
                  </button>
                )}
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <input
                  type="number"
                  min={1}
                  required
                  value={orderIndex}
                  onChange={(e) => setOrderIndex(Number(e.target.value))}
                  placeholder="Order #"
                  className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
                <input
                  required
                  value={codeName}
                  onChange={(e) => setCodeName(e.target.value)}
                  placeholder="Code Name (e.g. CASE FILE #05)"
                  className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
                <input
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Clue Title"
                  className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
              </div>

              <textarea
                required
                rows={2}
                value={briefingText}
                onChange={(e) => setBriefingText(e.target.value)}
                placeholder="Story briefing shown BEFORE minigame is solved..."
                className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
              />

              <textarea
                required
                rows={2}
                value={revealedText}
                onChange={(e) => setRevealedText(e.target.value)}
                placeholder="Clue text revealed AFTER minigame is solved..."
                className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
              />

              <div className="grid gap-3 sm:grid-cols-2">
                <input
                  required
                  value={locationHint}
                  onChange={(e) => setLocationHint(e.target.value)}
                  placeholder="Campus Location Hint"
                  className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
                <input
                  value={facultyHint}
                  onChange={(e) => setFacultyHint(e.target.value)}
                  placeholder="Optional Faculty / Organizer Witness Hint"
                  className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-4">
                <label className="flex items-center gap-2 text-xs text-[#E8DFCA]">
                  <input
                    type="checkbox"
                    checked={requiresPhoto}
                    onChange={(e) => setRequiresPhoto(e.target.checked)}
                  />
                  Require Photo Proof
                </label>
                <input
                  type="number"
                  value={basePoints}
                  onChange={(e) => setBasePoints(Number(e.target.value))}
                  placeholder="Base Points"
                  className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
                <input
                  type="number"
                  value={minPoints}
                  onChange={(e) => setMinPoints(Number(e.target.value))}
                  placeholder="Min Points"
                  className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
                <input
                  type="number"
                  value={decayPerMin}
                  onChange={(e) => setDecayPerMin(Number(e.target.value))}
                  placeholder="Decay / Min"
                  className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
              </div>

              {requiresPhoto && (
                <input
                  value={photoPrompt}
                  onChange={(e) => setPhotoPrompt(e.target.value)}
                  placeholder="Photo proof instructions for teams"
                  className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
              )}

              {/* Minigame Builder */}
              <div className="space-y-3 rounded-xl border border-[#D4A359]/30 bg-black/35 p-4">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="font-mono-case text-xs font-bold uppercase text-[#D4A359]">
                    Minigame Type:
                  </span>
                  {(["pin_code", "trivia", "photo_match"] as MinigameType[]).map((mt) => (
                    <button
                      key={mt}
                      type="button"
                      onClick={() => setMgType(mt)}
                      className={`rounded-lg px-3 py-1 font-mono-case text-xs uppercase ${
                        mgType === mt ? "bg-[#C81D25] text-white" : "bg-white/10 text-[#C8C0B0]"
                      }`}
                    >
                      {mt.replace("_", " ")}
                    </button>
                  ))}
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <input
                    required
                    value={mgTitle}
                    onChange={(e) => setMgTitle(e.target.value)}
                    placeholder="Minigame Title"
                    className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                  />
                  <input
                    required
                    value={mgInstructions}
                    onChange={(e) => setMgInstructions(e.target.value)}
                    placeholder="Instructions shown to team"
                    className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                  />
                </div>

                {mgType === "pin_code" && (
                  <div className="grid gap-3 sm:grid-cols-2">
                    <input
                      required
                      value={secretPin}
                      onChange={(e) => setSecretPin(e.target.value)}
                      placeholder="Secret PIN / Code (e.g. 7391)"
                      className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 font-mono-case text-xs text-white"
                    />
                    <input
                      value={pinHint}
                      onChange={(e) => setPinHint(e.target.value)}
                      placeholder="Optional hint for teams"
                      className="rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                    />
                  </div>
                )}

                {mgType === "trivia" && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs text-[#C8C0B0]">
                        Write custom questions below or pick directly from the database:
                      </span>
                      <button
                        type="button"
                        onClick={() => setShowTriviaBank((v) => !v)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-[#D4A359]/50 bg-[#D4A359]/15 px-3 py-1.5 font-mono-case text-[11px] font-bold text-[#F4EFE4] hover:bg-[#D4A359]/25"
                      >
                        <Database className="h-3.5 w-3.5" />
                        {showTriviaBank ? "Hide Question Bank" : `Pick from Trivia Bank (${triviaBank.length})`}
                      </button>
                    </div>

                    {showTriviaBank && (
                      <div className="max-h-56 space-y-1.5 overflow-y-auto rounded-xl border border-white/15 bg-black/60 p-3">
                        {triviaBank.map((bq) => (
                          <div
                            key={bq.id}
                            className="flex items-center justify-between gap-2 rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2 text-xs"
                          >
                            <div className="min-w-0">
                              <span className="mr-2 font-mono-case text-[10px] text-[#D4A359]">
                                [{bq.category}]
                              </span>
                              <span className="text-[#F4EFE4]">{bq.question}</span>
                            </div>
                            <button
                              type="button"
                              onClick={() => {
                                setTriviaQuestions((prev) => {
                                  const cleaned = prev.filter((x) => x.question.trim() !== "");
                                  return [
                                    ...cleaned,
                                    {
                                      id: `q${cleaned.length + 1}`,
                                      question: bq.question,
                                      options: [...bq.options],
                                      correct_index: bq.correct_index,
                                    },
                                  ];
                                });
                                notify(`Added "${bq.question.slice(0, 32)}..." from bank!`);
                              }}
                              className="shrink-0 rounded bg-[#C81D25] px-2.5 py-1 font-mono-case text-[10px] font-bold uppercase text-white hover:bg-[#A4161A]"
                            >
                              + Use
                            </button>
                          </div>
                        ))}
                      </div>
                    )}

                    {triviaQuestions.map((q, qi) => (
                      <div key={q.id} className="space-y-2 rounded-lg border border-white/10 p-3">
                        <input
                          required
                          value={q.question}
                          onChange={(e) =>
                            setTriviaQuestions((prev) =>
                              prev.map((x, i) => (i === qi ? { ...x, question: e.target.value } : x))
                            )
                          }
                          placeholder={`Question ${qi + 1}`}
                          className="w-full rounded border border-white/15 bg-black/50 px-2.5 py-1.5 text-xs text-white"
                        />
                        <div className="grid grid-cols-2 gap-2">
                          {q.options.map((opt, oi) => (
                            <div key={oi} className="flex items-center gap-1.5">
                              <input
                                type="radio"
                                name={`correct-${qi}`}
                                checked={q.correct_index === oi}
                                onChange={() =>
                                  setTriviaQuestions((prev) =>
                                    prev.map((x, i) => (i === qi ? { ...x, correct_index: oi } : x))
                                  )
                                }
                              />
                              <input
                                required
                                value={opt}
                                onChange={(e) =>
                                  setTriviaQuestions((prev) =>
                                    prev.map((x, i) =>
                                      i === qi
                                        ? {
                                            ...x,
                                            options: x.options.map((o, j) =>
                                              j === oi ? e.target.value : o
                                            ),
                                          }
                                        : x
                                    )
                                  )
                                }
                                placeholder={`Option ${oi + 1}`}
                                className="w-full rounded border border-white/15 bg-black/50 px-2 py-1 text-xs text-white"
                              />
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                    <button
                      type="button"
                      onClick={() =>
                        setTriviaQuestions((p) => [
                          ...p,
                          {
                            id: `q${p.length + 1}`,
                            question: "",
                            options: ["", "", "", ""],
                            correct_index: 0,
                          },
                        ])
                      }
                      className="text-xs font-semibold text-[#D4A359] hover:underline"
                    >
                      + Add Another Question
                    </button>
                  </div>
                )}

                {mgType === "photo_match" && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <input
                        value={photoPromptMg}
                        onChange={(e) => setPhotoPromptMg(e.target.value)}
                        placeholder="Prompt for personality selection"
                        className="flex-1 rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                      />
                      <button
                        type="button"
                        onClick={() => setShowFacesBank((v) => !v)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-[#D4A359]/50 bg-[#D4A359]/15 px-3 py-2 font-mono-case text-[11px] font-bold text-[#F4EFE4] hover:bg-[#D4A359]/25"
                      >
                        <Database className="h-3.5 w-3.5" />
                        {showFacesBank
                          ? "Hide Faces Bank"
                          : `Pick from Famous Faces (${personalitiesBank.length})`}
                      </button>
                    </div>

                    {showFacesBank && (
                      <div className="grid max-h-60 grid-cols-2 gap-2 overflow-y-auto rounded-xl border border-white/15 bg-black/60 p-3 sm:grid-cols-4">
                        {personalitiesBank.map((fp) => (
                          <button
                            key={fp.id}
                            type="button"
                            onClick={() => {
                              setPhotoItems((prev) => {
                                const cleaned = prev.filter((x) => x.name.trim() !== "");
                                return [
                                  ...cleaned,
                                  {
                                    id: `p${cleaned.length + 1}`,
                                    name: fp.name,
                                    image_url: fp.image_url,
                                    is_correct: false,
                                  },
                                ];
                              });
                              notify(`Added ${fp.name} from Famous Faces bank!`);
                            }}
                            className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/[0.03] p-2 text-left transition hover:border-[#D4A359]"
                          >
                            <img
                              src={fp.image_url}
                              alt={fp.name}
                              loading="lazy"
                              className="h-9 w-9 shrink-0 rounded object-cover"
                            />
                            <div className="min-w-0">
                              <div className="truncate text-xs font-semibold text-white">{fp.name}</div>
                              <div className="truncate font-mono-case text-[10px] text-[#D4A359]">
                                + {fp.category}
                              </div>
                            </div>
                          </button>
                        ))}
                      </div>
                    )}

                    {photoItems.map((it, idx) => (
                      <div key={it.id} className="grid items-center gap-2 sm:grid-cols-4">
                        <input
                          required
                          value={it.name}
                          onChange={(e) =>
                            setPhotoItems((prev) =>
                              prev.map((x, i) => (i === idx ? { ...x, name: e.target.value } : x))
                            )
                          }
                          placeholder="Personality Name"
                          className="rounded border border-white/15 bg-black/50 px-2.5 py-1.5 text-xs text-white"
                        />
                        <input
                          required
                          value={it.image_url}
                          onChange={(e) =>
                            setPhotoItems((prev) =>
                              prev.map((x, i) => (i === idx ? { ...x, image_url: e.target.value } : x))
                            )
                          }
                          placeholder="Image URL or upload →"
                          className="rounded border border-white/15 bg-black/50 px-2.5 py-1.5 text-xs text-white"
                        />
                        <label className="inline-flex cursor-pointer items-center justify-center gap-1 rounded border border-white/15 bg-white/5 px-2 py-1.5 text-xs text-[#D4A359] hover:bg-white/10">
                          <Upload className="h-3.5 w-3.5" /> Upload
                          <input
                            type="file"
                            accept="image/*"
                            className="hidden"
                            onChange={(e) =>
                              e.target.files?.[0] && handleUploadPersonalityImage(idx, e.target.files[0])
                            }
                          />
                        </label>
                        <label className="flex items-center gap-1.5 text-xs text-emerald-300">
                          <input
                            type="checkbox"
                            checked={it.is_correct}
                            onChange={(e) =>
                              setPhotoItems((prev) =>
                                prev.map((x, i) =>
                                  i === idx ? { ...x, is_correct: e.target.checked } : x
                                )
                              )
                            }
                          />
                          Correct Match
                        </label>
                      </div>
                    ))}
                    <button
                      type="button"
                      onClick={() =>
                        setPhotoItems((p) => [
                          ...p,
                          { id: `p${p.length + 1}`, name: "", image_url: "", is_correct: false },
                        ])
                      }
                      className="text-xs font-semibold text-[#D4A359] hover:underline"
                    >
                      + Add Personality Portrait
                    </button>
                  </div>
                )}
              </div>

              <button
                type="submit"
                className="w-full rounded-xl bg-[#C81D25] py-3 font-mono-case text-sm font-bold uppercase text-white hover:bg-[#A4161A]"
              >
                {editingClueId ? "Update Clue & Minigame" : "Save Clue & Minigame"}
              </button>
            </form>
          )}

          {/* Visual Workflow Pipeline for Selected Track */}
          <div className="space-y-2">
            {visibleClues.length === 0 ? (
              <div className="dossier-card rounded-2xl p-8 text-center text-xs text-[#9E9688]">
                No clues in this track yet. Click <strong>Add Clue</strong> above to start building this workflow!
              </div>
            ) : (
              visibleClues.map((c) => (
                <div key={c.id} className="flex flex-col items-center">
                  <div
                    className="dossier-card flex w-full flex-wrap items-center justify-between gap-4 rounded-xl border-l-4 p-4"
                    style={{ borderLeftColor: selectedTrack?.color || "#C81D25" }}
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2 font-mono-case text-xs">
                        <span className="font-bold text-[#D4A359]">STEP #{c.order_index}</span>
                        <span className="text-[#E5383B]">{c.code_name}</span>
                        <span className="rounded bg-white/10 px-2 py-0.5 text-[10px] uppercase text-[#E8DFCA]">
                          {c.minigame?.type || "none"}
                        </span>
                        {c.requires_photo_proof && (
                          <span className="rounded bg-amber-500/20 px-2 py-0.5 text-[10px] text-amber-300">
                            Photo Gate
                          </span>
                        )}
                      </div>
                      <h4 className="font-display mt-1 text-base font-bold text-white">{c.title}</h4>
                      <p className="text-xs text-[#9E9688]">
                        Location: {c.location_hint} • Base: {c.base_points} pts (min {c.min_points}, -
                        {c.decay_per_min}/min)
                        {c.minigame?.type === "pin_code" &&
                          ` • Secret PIN: ${c.minigame.config?.secret_pin}`}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleStartEditClue(c)}
                        className="rounded-lg border border-[#D4A359]/40 p-2 text-[#D4A359] hover:bg-[#D4A359]/15"
                        title="Edit Clue & Minigame"
                      >
                        <Pencil className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteClue(c.id)}
                        className="rounded-lg border border-[#C81D25]/40 p-2 text-[#FF6B70] hover:bg-[#C81D25]/20"
                        title="Delete Clue"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                  <ArrowDown className="my-1.5 h-4 w-4 text-[#D4A359]/60" />
                </div>
              ))
            )}

            {/* Shared Final Convergence Node */}
            <div className="dossier-card-crimson flex items-center justify-between rounded-xl p-4">
              <div className="flex items-center gap-3">
                <Gavel className="h-5 w-5 text-[#D4A359]" />
                <div>
                  <div className="font-mono-case text-[10px] font-bold uppercase text-[#D4A359]">
                    SHARED FINALE (ALL TRACKS CONVERGE HERE)
                  </div>
                  <div className="font-display text-sm font-bold text-white">
                    Final Accusation: {settingsForm?.final_suspect} • {settingsForm?.final_weapon} •{" "}
                    {settingsForm?.final_location}
                  </div>
                </div>
              </div>
              <span className="font-mono-case text-xs font-bold text-emerald-300">
                +{settingsForm?.final_bonus_points ?? 1000} PTS
              </span>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: SQUADS & ELIMINATIONS */}
      {tab === "teams" && (
        <div className="dossier-card overflow-hidden rounded-2xl">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-white/10 bg-black/40 font-mono-case text-[11px] uppercase text-[#D4A359]">
                <tr>
                  <th className="px-4 py-3">Rank</th>
                  <th className="px-4 py-3">Squad</th>
                  <th className="px-4 py-3">Assigned Track</th>
                  <th className="px-4 py-3">Case Access</th>
                  <th className="px-4 py-3">Progress</th>
                  <th className="px-4 py-3">Points</th>
                  <th className="px-4 py-3 text-right">Elimination Control</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {teams.map((t) => {
                  const isOpen = Boolean(settingsForm?.is_active || t.game_unlocked);
                  return (
                  <tr key={t.id} className={t.is_eliminated ? "bg-[#C81D25]/10" : ""}>
                    <td className="px-4 py-3 font-mono-case text-xs font-bold text-[#D4A359]">
                      #{t.rank}
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-white">{t.team_name}</div>
                      <div className="text-xs text-[#9E9688]">
                        @{t.username} {t.members ? `• ${t.members}` : ""}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <select
                        value={t.track_id || ""}
                        onChange={(e) => e.target.value && handleAssignTrack(t.id, e.target.value)}
                        className="rounded-lg border border-white/15 bg-black/60 px-2.5 py-1.5 text-xs text-[#F4EFE4] focus:border-[#D4A359] focus:outline-none"
                      >
                        {tracks.map((tr) => (
                          <option key={tr.id} value={tr.id}>
                            {tr.name}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="px-4 py-3">
                      {isOpen ? (
                        <button
                          type="button"
                          onClick={() => handleToggleTeamUnlock(t.id, false)}
                          disabled={Boolean(settingsForm?.is_active)}
                          title={
                            settingsForm?.is_active
                              ? "Global game is LIVE for all teams (click Lock All Cases above to manage per-team)"
                              : "Close cases for this squad"
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/50 bg-emerald-500/15 px-2.5 py-1 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/25 disabled:opacity-60"
                        >
                          <Unlock className="h-3.5 w-3.5" /> Unlocked
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={() => handleToggleTeamUnlock(t.id, true)}
                          className="inline-flex items-center gap-1 rounded-lg border border-[#D4A359]/60 bg-[#D4A359]/15 px-2.5 py-1 text-xs font-semibold text-[#F4D08C] hover:bg-[#D4A359]/25"
                        >
                          <Lock className="h-3.5 w-3.5" /> Unlock Team
                        </button>
                      )}
                    </td>
                    <td className="px-4 py-3 font-mono-case text-xs text-[#D4C9B8]">
                      {t.completed_clues} / {t.total_clues}
                    </td>
                    <td className="px-4 py-3 font-mono-case font-bold text-white">{t.total_points}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-2">
                        {t.is_eliminated ? (
                          <button
                            onClick={() => handleEliminate(t.id, false)}
                            className="inline-flex items-center gap-1 rounded-lg border border-emerald-500/50 bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-500/25"
                          >
                            <RotateCcw className="h-3.5 w-3.5" /> Reinstate
                          </button>
                        ) : (
                          <button
                            onClick={() => handleEliminate(t.id, true)}
                            className="inline-flex items-center gap-1 rounded-lg border border-[#C81D25]/60 bg-[#C81D25]/20 px-3 py-1.5 text-xs font-semibold text-[#FF8A8E] hover:bg-[#C81D25]/35"
                          >
                            <Ban className="h-3.5 w-3.5" /> Eliminate
                          </button>
                        )}
                        <button
                          onClick={() => handleDeleteTeam(t.id, t.team_name || t.username)}
                          title="Delete Squad"
                          className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-white/5 px-2.5 py-1.5 text-xs font-semibold text-[#B8B0A0] hover:border-[#C81D25] hover:bg-[#C81D25]/25 hover:text-white"
                        >
                          <Trash2 className="h-3.5 w-3.5" /> Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                  );
                })}
                {teams.length === 0 && (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-xs text-[#9E9688]">
                      No teams registered yet. Share your Event Join Code ({settingsForm?.join_code})!
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: EVENT SETTINGS & ACCUSATIONS */}
      {tab === "settings" && settingsForm && (
        <div className="grid gap-6 lg:grid-cols-2">
          <form onSubmit={handleSaveSettings} className="dossier-card space-y-4 rounded-2xl p-6">
            <h3 className="font-display text-lg font-bold text-[#F4EFE4]">
              Competition Settings & Final Solution
            </h3>

            <div>
              <label className="mb-1 block font-mono-case text-[11px] uppercase text-[#D4A359]">
                Event Join Code (Teams enter this to register)
              </label>
              <input
                value={settingsForm.join_code}
                onChange={(e) => setSettingsForm({ ...settingsForm, join_code: e.target.value })}
                className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 font-mono-case text-sm uppercase text-white"
              />
            </div>

            <div>
              <label className="mb-1 block font-mono-case text-[11px] uppercase text-[#D4A359]">
                Event Title
              </label>
              <input
                value={settingsForm.event_title}
                onChange={(e) => setSettingsForm({ ...settingsForm, event_title: e.target.value })}
                className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
              />
            </div>

            <label className="flex items-center gap-2 text-xs text-[#F4EFE4]">
              <input
                type="checkbox"
                checked={settingsForm.is_active}
                onChange={(e) => setSettingsForm({ ...settingsForm, is_active: e.target.checked })}
              />
              Event Active (uncheck to pause all team submissions)
            </label>

            <div className="grid gap-3 border-t border-white/10 pt-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-mono-case text-[10px] uppercase text-[#D4A359]">
                  Final Suspect
                </label>
                <input
                  value={settingsForm.final_suspect}
                  onChange={(e) => setSettingsForm({ ...settingsForm, final_suspect: e.target.value })}
                  className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="mb-1 block font-mono-case text-[10px] uppercase text-[#D4A359]">
                  Final Weapon
                </label>
                <input
                  value={settingsForm.final_weapon}
                  onChange={(e) => setSettingsForm({ ...settingsForm, final_weapon: e.target.value })}
                  className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="mb-1 block font-mono-case text-[10px] uppercase text-[#D4A359]">
                  Final Location
                </label>
                <input
                  value={settingsForm.final_location}
                  onChange={(e) => setSettingsForm({ ...settingsForm, final_location: e.target.value })}
                  className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="mb-1 block font-mono-case text-[10px] uppercase text-[#D4A359]">
                  Master Seal Code
                </label>
                <input
                  value={settingsForm.final_secret_code}
                  onChange={(e) =>
                    setSettingsForm({ ...settingsForm, final_secret_code: e.target.value })
                  }
                  className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 font-mono-case text-xs text-white"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 block font-mono-case text-[10px] uppercase text-[#D4A359]">
                  Pre-Clue Wrong Answer Penalty (Seconds)
                </label>
                <input
                  type="number"
                  min={0}
                  max={300}
                  value={settingsForm.gate_penalty_seconds ?? 5}
                  onChange={(e) =>
                    setSettingsForm({
                      ...settingsForm,
                      gate_penalty_seconds: Math.max(0, Number(e.target.value) || 0),
                    })
                  }
                  className="w-full rounded-lg border border-white/15 bg-black/50 px-3 py-2 font-mono-case text-xs text-white"
                />
              </div>
            </div>

            <button
              type="submit"
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#D4A359] py-2.5 font-mono-case text-xs font-bold uppercase text-[#090A0F] hover:bg-[#E4B870]"
            >
              <Save className="h-4 w-4" /> Save Settings
            </button>
          </form>

          <div className="dossier-card rounded-2xl p-6">
            <h3 className="font-display text-lg font-bold text-[#F4EFE4]">
              Final Accusations Log ({accusations.length})
            </h3>
            <div className="mt-4 space-y-3">
              {accusations.length === 0 ? (
                <p className="text-xs text-[#9E9688]">No teams have submitted a final accusation yet.</p>
              ) : (
                accusations.map((a) => (
                  <div
                    key={a.id}
                    className={`rounded-xl border p-3.5 text-xs ${
                      a.is_correct
                        ? "border-emerald-500/50 bg-emerald-500/10"
                        : "border-white/10 bg-black/40"
                    }`}
                  >
                    <div className="flex items-center justify-between font-semibold">
                      <span className="text-white">{a.team_name}</span>
                      <span className={a.is_correct ? "text-emerald-300" : "text-[#FF8A8E]"}>
                        {a.is_correct ? `SOLVED (+${a.points_awarded} pts)` : "INCORRECT"}
                      </span>
                    </div>
                    <p className="mt-1 text-[#C8C0B0]">
                      {a.suspect} • {a.weapon} • {a.location} ({a.secret_code})
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
