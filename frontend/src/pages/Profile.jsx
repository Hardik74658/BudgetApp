import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function Profile(){
  const [me, setMe] = useState(null);
  const [theme, setTheme] = useState(localStorage.getItem("pb_theme") || "light");
  useEffect(()=>{ api.get("/auth/me").then(({data})=> setMe(data)); },[]);
  const logout = ()=> { localStorage.removeItem("pb_access_token"); localStorage.removeItem("pb_refresh_token"); window.location.href = "/"; };
  const toggleTheme = ()=> { const next = theme === 'dark' ? 'light' : 'dark'; setTheme(next); localStorage.setItem('pb_theme', next); document.documentElement.classList.toggle('dark', next==='dark'); };
  return (
    <div className="max-w-3xl mx-auto p-4 space-y-6" data-testid="profile-page">
      <Card className="rounded-2xl card-hover"><CardContent className="p-5 space-y-1">
        <div className="font-semibold mb-1">Profile</div>
        {me && <>
          <div className="text-sm" data-testid="profile-name">Name: {me.name || '—'}</div>
          <div className="text-sm" data-testid="profile-email">Email: {me.email}</div>
        </>}
      </CardContent></Card>
      <div className="flex gap-3">
        <Button className="rounded-full bg-[#4B0082] text-white" onClick={toggleTheme} data-testid="toggle-theme-button">Toggle {theme==='dark'?'Light':'Dark'} Mode</Button>
        <Button variant="destructive" className="rounded-full bg-[#DC2626]" onClick={logout} data-testid="logout-button">Logout</Button>
      </div>
    </div>
  );
}
