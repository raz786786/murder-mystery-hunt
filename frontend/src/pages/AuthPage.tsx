import React, { useEffect, useState } from "react";
import { KeyRound, Shield, Skull, UserPlus, LogIn } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

export const AuthPage: React.FC = () => {
  const { setSession } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [eventInfo, setEventInfo] = useState<{
    event_title: string;
    event_subtitle: string;
    admin_mfa_enabled?: boolean;
  }>({
    event_title: "The Crimson Gala — Murder Mystery Hunt",
    event_subtitle: "Follow the interconnected clues, interrogate witnesses, and unmask the killer.",
    admin_mfa_enabled: false,
  });

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [teamName, setTeamName] = useState("");
  const [members, setMembers] = useState("");
  const [joinCode, setJoinCode] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.getEventInfo().then(setEventInfo).catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "login") {
        const res = await api.login({ username, password, mfa_code: mfaCode || undefined });
        setSession(res.access_token, res.user);
      } else {
        const res = await api.registerTeam({
          username,
          password,
          team_name: teamName,
          members,
          join_code: joinCode,
        });
        setSession(res.access_token, res.user);
      }
    } catch (err: any) {
      setError(err.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col items-center justify-center px-4 py-10">
      <div className="mb-8 max-w-xl text-center">
        <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-[#C81D25]/60 bg-[#C81D25]/15 text-[#E5383B] shadow-lg shadow-[#C81D25]/20">
          <Skull className="h-7 w-7" />
        </div>
        <div className="stamp-badge mb-2 inline-block rounded-full border border-[#D4A359]/40 bg-[#D4A359]/10 px-3 py-1 text-[10px] font-semibold text-[#E8C688]">
          CLASSIFIED SOCIETY INVESTIGATION
        </div>
        <h1 className="font-display text-3xl font-extrabold tracking-wide text-[#F4EFE4] sm:text-4xl">
          {eventInfo.event_title}
        </h1>
        <p className="mt-2 text-sm text-[#B8B0A0]">{eventInfo.event_subtitle}</p>
      </div>

      <div className="dossier-card w-full max-w-md rounded-2xl p-6 sm:p-7">
        <div className="mb-6 grid grid-cols-2 gap-2 rounded-xl bg-black/40 p-1">
          <button
            type="button"
            onClick={() => {
              setMode("login");
              setError("");
            }}
            className={`flex items-center justify-center gap-2 rounded-lg py-2 text-xs font-semibold transition sm:text-sm ${
              mode === "login"
                ? "bg-[#C81D25] text-white shadow"
                : "text-[#B8B0A0] hover:text-white"
            }`}
          >
            <LogIn className="h-4 w-4" />
            Team / Admin Login
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("register");
              setError("");
            }}
            className={`flex items-center justify-center gap-2 rounded-lg py-2 text-xs font-semibold transition sm:text-sm ${
              mode === "register"
                ? "bg-[#C81D25] text-white shadow"
                : "text-[#B8B0A0] hover:text-white"
            }`}
          >
            <UserPlus className="h-4 w-4" />
            Register Squad
          </button>
        </div>

        {error && (
          <div className="mb-4 rounded-lg border border-[#C81D25]/60 bg-[#C81D25]/15 px-3.5 py-2.5 text-xs text-[#FFD4D6]">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <>
              <div>
                <label className="mb-1 block font-mono-case text-[11px] uppercase tracking-wider text-[#D4A359]">
                  Event Join Code
                </label>
                <div className="relative">
                  <KeyRound className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#D4A359]" />
                  <input
                    required
                    value={joinCode}
                    onChange={(e) => setJoinCode(e.target.value)}
                    placeholder="e.g. NOIR2026"
                    className="w-full rounded-xl border border-white/15 bg-black/45 py-2.5 pl-9 pr-3.5 font-mono-case text-sm uppercase tracking-wider text-white placeholder:text-white/25 focus:border-[#C81D25] focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block font-mono-case text-[11px] uppercase tracking-wider text-[#D4A359]">
                  Squad / Team Name
                </label>
                <input
                  required
                  value={teamName}
                  onChange={(e) => setTeamName(e.target.value)}
                  placeholder="e.g. Baker Street Irregulars"
                  className="w-full rounded-xl border border-white/15 bg-black/45 px-3.5 py-2.5 text-sm text-white placeholder:text-white/25 focus:border-[#C81D25] focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block font-mono-case text-[11px] uppercase tracking-wider text-[#D4A359]">
                  Team Members
                </label>
                <input
                  value={members}
                  onChange={(e) => setMembers(e.target.value)}
                  placeholder="e.g. Ali, Sara, Hamza"
                  className="w-full rounded-xl border border-white/15 bg-black/45 px-3.5 py-2.5 text-sm text-white placeholder:text-white/25 focus:border-[#C81D25] focus:outline-none"
                />
              </div>
            </>
          )}

          <div>
            <label className="mb-1 block font-mono-case text-[11px] uppercase tracking-wider text-[#D4A359]">
              Username
            </label>
            <input
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder={mode === "login" ? "Team username or admin" : "Choose a login handle"}
              className="w-full rounded-xl border border-white/15 bg-black/45 px-3.5 py-2.5 text-sm text-white placeholder:text-white/25 focus:border-[#C81D25] focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block font-mono-case text-[11px] uppercase tracking-wider text-[#D4A359]">
              Password
            </label>
            <input
              required
              type="password"
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-xl border border-white/15 bg-black/45 px-3.5 py-2.5 text-sm text-white placeholder:text-white/25 focus:border-[#C81D25] focus:outline-none"
            />
          </div>

          {mode === "login" && eventInfo.admin_mfa_enabled && (
            <div>
              <label className="mb-1 block font-mono-case text-[11px] uppercase tracking-wider text-[#D4A359]">
                Admin MFA Code (Admins Only)
              </label>
              <input
                type="password"
                autoComplete="one-time-code"
                value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                placeholder="Enter 2FA code if signing in as Admin"
                className="w-full rounded-xl border border-white/15 bg-black/45 px-3.5 py-2.5 font-mono-case text-sm text-white placeholder:text-white/25 focus:border-[#C81D25] focus:outline-none"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="mt-2 w-full rounded-xl bg-[#C81D25] py-3 font-mono-case text-sm font-bold uppercase tracking-wider text-white transition hover:bg-[#A4161A] disabled:opacity-50"
          >
            {loading
              ? "Authenticating..."
              : mode === "login"
                ? "Enter Case Room"
                : "Enlist Detective Squad"}
          </button>
        </form>

        <div className="mt-5 flex items-center justify-center gap-1.5 border-t border-white/10 pt-4 text-[11px] text-[#9E9688]">
          <Shield className="h-3.5 w-3.5 text-[#D4A359]" />
          <span>Organizers: Sign in with your Admin credentials above.</span>
        </div>
      </div>
    </div>
  );
};
