import React from "react";
import { Award, LogOut, ShieldAlert, Skull, Trophy, FileSearch } from "lucide-react";
import { useAuth } from "../context/AuthContext";

interface NavbarProps {
  activeTab: string;
  onNavigate: (tab: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({ activeTab, onNavigate }) => {
  const { user, logout } = useAuth();
  if (!user) return null;

  return (
    <header className="sticky top-0 z-40 border-b border-[#D4A359]/20 bg-[#090A0F]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
        <button
          onClick={() => onNavigate(user.role === "admin" ? "admin" : "caseboard")}
          className="flex items-center gap-2.5 text-left"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#C81D25]/60 bg-[#C81D25]/15 text-[#E5383B]">
            <Skull className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-sm font-bold tracking-wider text-[#F4EFE4] sm:text-base">
              CRIMSON GALA
            </div>
            <div className="font-mono-case text-[10px] uppercase tracking-widest text-[#D4A359]">
              {user.role === "admin" ? "HQ Command Center" : user.team_name || user.username}
            </div>
          </div>
        </button>

        <nav className="flex items-center gap-2 sm:gap-3">
          {user.role === "team" && (
            <>
              <button
                onClick={() => onNavigate("caseboard")}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition sm:text-sm ${
                  activeTab === "caseboard"
                    ? "border border-[#C81D25]/60 bg-[#C81D25]/20 text-white"
                    : "text-[#B8B0A0] hover:bg-white/5 hover:text-white"
                }`}
              >
                <FileSearch className="h-4 w-4" />
                <span className="hidden sm:inline">Caseboard</span>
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
                <span className="hidden sm:inline">Leaderboard</span>
              </button>
              <div className="flex items-center gap-1 rounded-lg border border-[#D4A359]/30 bg-[#D4A359]/10 px-2 py-1 font-mono-case text-[11px] text-[#E8C688] sm:px-2.5 sm:text-xs">
                <Award className="h-3.5 w-3.5 shrink-0" />
                <span>{user.total_points}</span>
                <span className="hidden sm:inline">PTS</span>
              </div>
            </>
          )}

          {user.role === "admin" && (
            <>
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
            </>
          )}

          <button
            onClick={logout}
            title="Sign Out"
            className="flex items-center gap-1.5 rounded-lg border border-white/10 px-2.5 py-1.5 text-xs text-[#B8B0A0] transition hover:border-[#C81D25]/50 hover:text-white"
          >
            <LogOut className="h-4 w-4" />
            <span className="hidden sm:inline">Exit</span>
          </button>
        </nav>
      </div>
    </header>
  );
};
