import { useState } from "react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { toast } from "sonner";
import { useNavigate } from "react-router-dom";

export default function Signup() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(false);
  const nav = useNavigate();

  const onSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const { data } = await api.post("/auth/signup", { email, password, name });
      localStorage.setItem("pb_access_token", data.tokens.access_token);
      localStorage.setItem("pb_refresh_token", data.tokens.refresh_token);
      toast.success("Account created!", { duration: 1500 });
      nav("/dashboard");
    } catch (err) {
      toast.error(err.response?.data?.detail?.message || "Signup failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto py-16 px-4">
      <Card className="rounded-2xl shadow-lg">
        <CardHeader>
          <CardTitle className="text-2xl" data-testid="signup-title">Create account</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={onSubmit} className="space-y-4" data-testid="signup-form">
            <Input data-testid="signup-name-input" placeholder="Name" value={name} onChange={(e)=>setName(e.target.value)} />
            <Input data-testid="signup-email-input" placeholder="Email" type="email" value={email} onChange={(e)=>setEmail(e.target.value)} required />
            <Input data-testid="signup-password-input" placeholder="Password" type="password" value={password} onChange={(e)=>setPassword(e.target.value)} required />
            <Button className="bg-[#4169E1] hover:bg-[#3258cf] rounded-full" type="submit" disabled={loading} data-testid="signup-form-submit-button">{loading?"Creating…":"Sign up"}</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
