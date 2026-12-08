import React from "react";
import {
  BarChart3,
  Bell,
  Crosshair,
  LogOut,
  Search,
  ShieldAlert,
  Trophy,
  User,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

interface NavbarProps {
  activeTab: string;
  onNavigate: (tab: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({ activeTab, onNavigate }) => {
  const { user, logout } = useAuth();
  if (!user) return null;

  const teamTabs = [
    { id: "caseboard", label: "Caseboard", icon: Crosshair },
    { id: "investigation", label: "Investigation", icon: Search },
    { id: "leaderboard", label: "Leaderboard", icon: BarChart3 },
    { id: "squad", label: "Squad", icon: Users },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-[#D4A359]/25 bg-[#090A0F]/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3">
        {/* Brand Left */}
        <button
          onClick={() => onNavigate(user.role === "admin" ? "admin" : "caseboard")}
          className="flex items-center gap-3 text-left"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-[#D4A359]/45 bg-gradient-to-br from-[#2B1215] to-[#12141C] text-[#D4A359] shadow-lg shadow-[#C81D25]/15">
            <Search className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-sm font-extrabold tracking-wider text-[#F4EFE4] sm:text-base">
              SCAVENGER HUNT 2026
            </div>
            <div className="font-mono-case text-[10px] font-bold uppercase tracking-[0.2em] text-[#E5383B]">
              {user.role === "admin" ? "HQ COMMAND CENTER" : "THE MURDER MYSTERY"}
            </div>
          </div>
        </button>

        {/* Center Navigation Tabs */}
        {user.role === "team" && (
          <nav className="flex items-center gap-1 rounded-xl border border-white/10 bg-black/40 p-1 sm:gap-2">
            {teamTabs.map((t) => {
              const Icon = t.icon;
              const isActive = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  onClick={() => onNavigate(t.id)}
                  className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition sm:px-3.5 sm:text-sm ${
                    isActive
                      ? "border border-[#C81D25]/70 bg-gradient-to-r from-[#C81D25]/35 to-[#6E1117]/40 text-white shadow-inner"
                      : "text-[#B8B0A0] hover:bg-white/5 hover:text-white"
                  }`}
                >
                  <Icon className={`h-4 w-4 ${isActive ? "text-[#FF6B70]" : "text-[#9E9688]"}`} />
                  <span className="hidden md:inline">{t.label}</span>
                </button>
              );
            })}
          </nav>
        )}

        {user.role === "admin" && (
          <nav className="flex items-center gap-2">
            <button
              onClick={() => onNavigate("admin")}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition sm:text-sm ${
                activeTab === "admin"
                  ? "border border-[#C81D25]/60 bg-[#C81D25]/20 text-white"
                  : "text-[#B8B0A0] hover:bg-white/5 hover:text-white"
              }`}
            >
              <ShieldAlert className="h-4 w-4" />
              <span>Admin HQ</span>
            </button>
            <button
              onClick={() => onNavigate("leaderboard")}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition sm:text-sm ${
                activeTab === "leaderboard"
                  ? "border border-[#D4A359]/60 bg-[#D4A359]/20 text-[#F4EFE4]"
                  : "text-[#B8B0A0] hover:bg-white/5 hover:text-white"
              }`}
            >
              <Trophy className="h-4 w-4" />
              <span className="hidden sm:inline">Standings</span>
            </button>
          </nav>
        )}

        {/* Right Utility Controls */}
        <div className="flex items-center gap-2 sm:gap-3">
          {user.role === "team" && (
            <button
              onClick={() => onNavigate("caseboard")}
              title="Case Alerts"
              className="relative hidden rounded-lg border border-white/10 bg-white/[0.03] p-2 text-[#D4A359] transition hover:border-[#D4A359]/40 sm:inline-flex"
            >
              <Bell className="h-4 w-4" />
              <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-[#E5383B]" />
            </button>
          )}
          <div className="hidden items-center gap-2 rounded-lg border border-[#D4A359]/30 bg-[#14161F] px-2.5 py-1.5 sm:flex">
            <User className="h-3.5 w-3.5 text-[#D4A359]" />
            <span className="max-w-[120px] truncate font-mono-case text-[11px] text-[#F4EFE4]">
              {user.team_name || user.username}
            </span>
          </div>
          <button
            onClick={logout}
            title="Sign Out"
            className="flex items-center gap-1.5 rounded-lg border border-white/10 px-2.5 py-1.5 text-xs text-[#B8B0A0] transition hover:border-[#C81D25]/50 hover:text-white"
          >
            <LogOut className="h-4 w-4" />
            <span className="hidden sm:inline">Exit</span>
          </button>
        </div>
      </div>
    </header>
  );
};
