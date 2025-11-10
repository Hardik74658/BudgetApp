import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

export default function OAuthRedirect() {
  const nav = useNavigate();

  useEffect(() => {
    // Parse fragment like #access_token=..&refresh_token=..
    const hash = window.location.hash || "";
    const cleaned = hash.startsWith("#") ? hash.slice(1) : hash;
    const params = new URLSearchParams(cleaned);
    const access = params.get("access_token");
    const refresh = params.get("refresh_token");
    if (access) {
      localStorage.setItem("pb_access_token", access);
    }
    if (refresh) {
      localStorage.setItem("pb_refresh_token", refresh);
    }
    if (access) {
      toast.success("Signed in with Google", { duration: 2000 });
      // slight delay so user sees toast
      setTimeout(() => nav("/dashboard"), 700);
    } else {
      toast.error("OAuth failed or cancelled", { duration: 3000 });
      setTimeout(() => nav("/auth/login"), 1000);
    }
  }, [nav]);

  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="text-center">
        <h2 className="text-2xl font-semibold mb-2">Signing you in…</h2>
        <p className="text-sm text-gray-500">Completing OAuth flow. You will be redirected shortly.</p>
      </div>
    </div>
  );
}
