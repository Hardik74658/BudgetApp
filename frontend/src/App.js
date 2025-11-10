import { useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate, Link } from "react-router-dom";
import api from "@/lib/api";
import "@/App.css";
import { Toaster } from "@/components/ui/sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

const isAuthed = () => !!localStorage.getItem("pb_access_token");

const Protected = ({ children }) => (isAuthed() ? children : <Navigate to="/auth/login" replace />);

const Nav = () => (
  <nav className="w-full border-b bg-white/70 dark:bg-[#0B0B0C]/70 backdrop-blur-sm sticky top-0 z-30">
    <div className="max-w-6xl mx-auto flex items-center justify-between py-3 px-4">
      <Link to="/" className="font-semibold text-xl" data-testid="topnav-logo">PulseBudget</Link>
      <div className="flex items-center gap-3">
        <Link to="/dashboard" data-testid="topnav-dashboard-link" className="text-sm nav-anim">Dashboard</Link>
        <Link to="/accounts" data-testid="topnav-accounts-link" className="text-sm nav-anim">Accounts</Link>
        <Link to="/transactions" data-testid="topnav-transactions-link" className="text-sm nav-anim">Transactions</Link>
        <Link to="/categories" data-testid="topnav-categories-link" className="text-sm nav-anim">Categories</Link>
        <Link to="/owes" data-testid="topnav-owes-link" className="text-sm nav-anim">Owes</Link>
        <Link to="/profile" data-testid="topnav-profile-link" className="text-sm nav-anim">Profile</Link>
      </div>
    </div>
  </nav>
);

const Landing = () => (
  <div className="min-h-screen bg-white dark:bg-[#0B0B0C]">
    <Nav />
    <section className="max-w-6xl mx-auto grid md:grid-cols-2 gap-8 items-center py-16 px-4">
      <div>
        <h1 className="text-5xl font-extrabold tracking-tight mb-4" data-testid="hero-title">Track money with joy.</h1>
        <p className="text-gray-600 dark:text-gray-300 mb-6" data-testid="hero-subtitle">Multi-accounts, smart transactions, and friendly owes—on a clean, rounded canvas.</p>
        <div className="flex gap-3">
          <Link to="/auth/signup" data-testid="cta-start-tracking">
            <Button className="rounded-full px-6 py-5 bg-[#4169E1] hover:bg-[#3258cf] btn-bounce" data-testid="hero-primary-cta">Start tracking</Button>
          </Link>
          <Link to="/auth/login" data-testid="cta-login">
            <Button variant="secondary" className="rounded-full px-6 py-5 bg-[#4B0082] text-white hover:opacity-90 btn-bounce" data-testid="hero-secondary-cta">Login</Button>
          </Link>
        </div>
      </div>
      <Card className="rounded-2xl shadow-xl border border-gray-100 dark:border-white/10 card-hover" data-testid="hero-screenshot-card">
        <CardContent className="p-6">
          <div className="h-64 bg-gradient-to-br from-[#90EE90]/30 to-[#4169E1]/20 rounded-xl" />
        </CardContent>
      </Card>
    </section>
    <footer className="py-8 text-center text-sm text-gray-500" data-testid="footer">© PulseBudget</footer>
  </div>
);

import Login from "@/pages/Login";
import Signup from "@/pages/Signup";
import Dashboard from "@/pages/Dashboard";
import Accounts from "@/pages/Accounts";
import Transactions from "@/pages/Transactions";
import Categories from "@/pages/Categories";
import Owes from "@/pages/Owes";
import Profile from "@/pages/Profile";
import OAuthRedirect from "@/pages/OAuthRedirect";

function App() {
  useEffect(() => {
    api.get("/").catch(() => {});
    // theme init
    const saved = localStorage.getItem("pb_theme") || "light";
    document.documentElement.classList.toggle("dark", saved === "dark");
  }, []);
  return (
    <div className="bg-white dark:bg-[#0B0B0C] text-gray-900 dark:text-white min-h-screen">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/auth/login" element={<Login />} />
          <Route path="/auth/signup" element={<Signup />} />
          <Route path="/auth/oauth-redirect" element={<OAuthRedirect />} />
          <Route path="/dashboard" element={<Protected><Nav /><Dashboard /></Protected>} />
          <Route path="/accounts" element={<Protected><Nav /><Accounts /></Protected>} />
          <Route path="/transactions" element={<Protected><Nav /><Transactions /></Protected>} />
          <Route path="/categories" element={<Protected><Nav /><Categories /></Protected>} />
          <Route path="/owes" element={<Protected><Nav /><Owes /></Protected>} />
          <Route path="/profile" element={<Protected><Nav /><Profile /></Protected>} />
        </Routes>
      </BrowserRouter>
      <Toaster />
    </div>
  );
}

export default App;
