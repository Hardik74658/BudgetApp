import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function Profile(){
  const [me, setMe] = useState(null);
  useEffect(()=>{ api.get("/auth/me").then(({data})=> setMe(data)); },[]);
  const logout = ()=> { localStorage.removeItem("pb_access_token"); localStorage.removeItem("pb_refresh_token"); window.location.href = "/"; };
  return (
    <div className="max-w-3xl mx-auto p-4 space-y-6" data-testid="profile-page">
      <Card className="rounded-2xl"><CardContent className="p-5">
        <div className="font-semibold mb-1">Profile</div>
        {me && <div className="text-sm text-gray-600" data-testid="profile-email">{me.email}</div>}
      </CardContent></Card>
      <div className="flex gap-3">
        <Button className="rounded-full bg-[#4B0082] text-white" onClick={()=> toast.info("Link Google coming soon") } data-testid="link-google-button">Link Google</Button>
        <Button variant="destructive" className="rounded-full bg-[#DC2626]" onClick={logout} data-testid="logout-button">Logout</Button>
      </div>
    </div>
  );
}
