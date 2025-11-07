import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { toast } from "sonner";
import { formatINR } from "@/lib/money";

export default function Accounts() {
  const [accounts, setAccounts] = useState([]);
  const [form, setForm] = useState({ name: "", type: "cash", currency: "INR", opening_balance: 0 });
  const [editing, setEditing] = useState({});

  const load = () => api.get("/accounts").then(({ data }) => setAccounts(data));
  useEffect(() => { load(); }, []);

  const add = async (e) => {
    e.preventDefault();
    try {
      await api.post("/accounts", form);
      toast.success("Account added");
      setForm({ name: "", type: "cash", currency: "INR", opening_balance: 0 });
      load();
    } catch (e) { toast.error("Failed to add account"); }
  };

  const saveBalance = async (id) => {
    try {
      const newBal = parseFloat(editing[id]);
      await api.patch(`/accounts/${id}`, { balance: isNaN(newBal) ? 0 : newBal });
      toast.success("Balance updated");
      setEditing((s)=> ({...s, [id]: undefined}));
      load();
    } catch (e) { toast.error("Failed to update balance"); }
  };

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-6" data-testid="accounts-page">
      <Card className="rounded-2xl card-hover"><CardContent className="p-5 grid md:grid-cols-4 gap-3">
        <Input data-testid="account-name-input" placeholder="Account name" value={form.name} onChange={(e)=>setForm({...form, name:e.target.value})} />
        <Select value={form.type} onValueChange={(v)=>setForm({...form, type:v})}>
          <SelectTrigger data-testid="account-type-select"><SelectValue placeholder="Type" /></SelectTrigger>
          <SelectContent>
            <SelectItem value="cash">Cash</SelectItem>
            <SelectItem value="bank">Bank</SelectItem>
            <SelectItem value="wallet">Wallet</SelectItem>
          </SelectContent>
        </Select>
        <Input data-testid="account-opening-balance-input" type="number" placeholder="Opening balance" value={form.opening_balance} onChange={(e)=>setForm({...form, opening_balance:parseFloat(e.target.value||0)})} />
        <Button onClick={add} data-testid="add-account-button" className="rounded-full bg-[#4169E1] hover:bg-[#3258cf] btn-bounce">Add</Button>
      </CardContent></Card>

      <div className="grid md:grid-cols-3 gap-4" data-testid="accounts-list">
        {accounts.map((a) => (
          <Card key={a.id} className="rounded-2xl border card-hover"><CardContent className="p-5 space-y-2">
            <div className="text-sm text-gray-500">{a.type}</div>
            <div className="text-xl font-semibold" data-testid={`account-name-${a.id}`}>{a.name}</div>
            <div className="text-2xl flex items-center gap-3" data-testid={`account-balance-${a.id}`}>
              {editing[a.id] !== undefined ? (
                <>
                  <Input data-testid={`edit-balance-input-${a.id}`} type="number" value={editing[a.id]} onChange={(e)=> setEditing((s)=>({...s, [a.id]: e.target.value}))} className="max-w-[160px]" />
                  <Button size="sm" className="rounded-full bg-[#4169E1] hover:bg-[#3258cf]" onClick={()=> saveBalance(a.id)} data-testid={`save-balance-button-${a.id}`}>Save</Button>
                </>
              ) : (
                <>
                  <span>{formatINR(a.balance)}</span>
                  <Button size="sm" variant="secondary" className="rounded-full bg-[#4B0082] text-white" onClick={()=> setEditing((s)=> ({...s, [a.id]: a.balance}))} data-testid={`edit-balance-button-${a.id}`}>Edit</Button>
                </>
              )}
            </div>
          </CardContent></Card>
        ))}
      </div>
    </div>
  );
}
