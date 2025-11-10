import { useState } from "react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { toast } from "sonner";
import { Link, useNavigate } from "react-router-dom";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  const onSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const { data } = await api.post("/auth/login", { email, password });
      localStorage.setItem("pb_access_token", data.tokens.access_token);
      localStorage.setItem("pb_refresh_token", data.tokens.refresh_token);
      toast.success("Welcome back!", { duration: 1500 });
      nav("/dashboard");
    } catch (err) {
      toast.error(err.response?.data?.message || err.response?.data?.detail?.message || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  const loginGoogle = () => {
    // Start OAuth flow by redirecting the browser to backend OAuth start
    const backend = process.env.REACT_APP_BACKEND_URL || "http://localhost:8000";
    window.location.href = `${backend}/api/auth/google`;
  };

  return (
    <div className="max-w-md mx-auto py-16 px-4">
      <Card className="rounded-2xl shadow-lg">
        <CardHeader>
          <CardTitle className="text-2xl" data-testid="login-title">Login</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4" data-testid="login-form">
            <Input data-testid="login-email-input" placeholder="Email" type="email" value={email} onChange={(e)=>setEmail(e.target.value)} required />
            <Input data-testid="login-password-input" placeholder="Password" type="password" value={password} onChange={(e)=>setPassword(e.target.value)} required />
            <div className="flex gap-3">
              <Button className="bg-[#4169E1] hover:bg-[#3258cf] rounded-full" type="submit" disabled={loading} data-testid="login-form-submit-button">{loading?"Signing in…":"Sign in"}</Button>
              <Button type="button" variant="secondary" className="rounded-full bg-[#4B0082] text-white" onClick={loginGoogle} data-testid="google-oauth-button">Google</Button>
            </div>
          </form>
          <p className="text-sm mt-4">No account? <Link to="/auth/signup" className="text-[#4169E1]" data-testid="goto-signup-link">Sign up</Link></p>
        </CardContent>
      </Card>
    </div>
  );
}
