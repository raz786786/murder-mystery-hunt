import React, { useEffect, useState } from "react";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { Navbar } from "./components/Navbar";
import { AuthPage } from "./pages/AuthPage";
import { TeamDashboard } from "./pages/TeamDashboard";
import { LeaderboardPage } from "./pages/LeaderboardPage";
import { AdminDashboard } from "./pages/AdminDashboard";

const AppShell: React.FC = () => {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState<string>("caseboard");

  useEffect(() => {
    if (user?.role === "admin") setActiveTab("admin");
    else if (user?.role === "team") setActiveTab("caseboard");
  }, [user?.role]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center font-mono-case text-sm text-[#D4A359]">
        Loading Crimson Gala Dossier...
      </div>
    );
  }

  if (!user) {
    return <AuthPage />;
  }

  return (
    <div className="min-h-screen pb-14">
      <Navbar activeTab={activeTab} onNavigate={setActiveTab} />
      <main className="mx-auto max-w-6xl px-4 pt-6">
        {activeTab === "leaderboard" ? (
          <LeaderboardPage />
        ) : user.role === "admin" ? (
          <AdminDashboard />
        ) : (
          <TeamDashboard onOpenLeaderboard={() => setActiveTab("leaderboard")} />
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
