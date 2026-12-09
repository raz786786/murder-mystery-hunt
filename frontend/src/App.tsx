import React, { useEffect, useState } from "react";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { Navbar } from "./components/Navbar";
import { AuthPage } from "./pages/AuthPage";
import { TeamDashboard } from "./pages/TeamDashboard";
import { LeaderboardPage } from "./pages/LeaderboardPage";
import { SquadsPage } from "./pages/SquadsPage";
import { AdminDashboard } from "./pages/AdminDashboard";

const AppShell: React.FC = () => {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState<string>("caseboard");
  const [openActiveSignal, setOpenActiveSignal] = useState(0);
  const [openBoardSignal, setOpenBoardSignal] = useState(0);

  useEffect(() => {
    if (user?.role === "admin") setActiveTab("admin");
    else if (user?.role === "team") setActiveTab("caseboard");
  }, [user?.role]);

  const handleNavigate = (tab: string) => {
    setActiveTab(tab);
    if (tab === "investigation") {
      setOpenActiveSignal((s) => s + 1);
    } else if (tab === "caseboard") {
      setOpenBoardSignal((s) => s + 1);
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center font-mono-case text-sm text-[#D4A359]">
        Loading Scavenger Hunt Dossier...
      </div>
    );
  }

  if (!user) {
    return <AuthPage />;
  }

  return (
    <div className="min-h-screen pb-14">
      <Navbar activeTab={activeTab} onNavigate={handleNavigate} />
      <main className="mx-auto max-w-7xl px-4 pt-6">
        {activeTab === "leaderboard" ? (
          <LeaderboardPage />
        ) : activeTab === "squad" && user.role === "team" ? (
          <SquadsPage />
        ) : user.role === "admin" ? (
          <AdminDashboard />
        ) : (
          <TeamDashboard
            openActiveSignal={openActiveSignal}
            openBoardSignal={openBoardSignal}
            onOpenLeaderboard={() => setActiveTab("leaderboard")}
          />
        )}
      </main>
    </div>
  );
};

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  );
}
