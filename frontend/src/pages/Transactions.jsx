import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from "@/components/ui/select";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import { formatINR } from "@/lib/money";

export default function Transactions() {
  const [items, setItems] = useState([]);
  const [q, setQ] = useState("");
  const [accounts, setAccounts] = useState([]);
  const [cats, setCats] = useState([]);

  const [form, setForm] = useState({ title: "", amount: 0, type: "expense", from_account_id: "", category_id: "", note: "", friend_email: "", sendRequest: false });

  const load = async () => {
    const [{ data: tx }, { data: acc }, { data: c }] = await Promise.all([
      api.get("/transactions", { params: { q } }), api.get("/accounts"), api.get("/categories"),
    ]);
    setItems(tx); setAccounts(acc); setCats(c);
  };
  useEffect(() => { load(); }, []);

  const createTx = async () => {
    try {
      if (form.sendRequest && form.friend_email) {
        await api.post("/requests", { target_email: form.friend_email, title: form.title, amount: form.amount, from_account_id: form.from_account_id, category_id: form.category_id, note: form.note });
        toast.success("Request sent");
      } else {
        await api.post("/transactions", { title: form.title, amount: form.amount, type: form.type, from_account_id: form.from_account_id, category_id: form.category_id, note: form.note });
        toast.success("Transaction added");
      }
      setForm({ title: "", amount: 0, type: "expense", from_account_id: "", category_id: "", note: "", friend_email: "", sendRequest: false });
      await load();
    } catch (e) { toast.error("Failed to add"); }
  };

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-4" data-testid="transactions-page">
      <Card className="rounded-2xl card-hover"><CardContent className="p-5 flex gap-3 items-center">
        <Input data-testid="transactions-search-input" placeholder="Search transactions" value={q} onChange={(e)=>setQ(e.target.value)} onKeyDown={(e)=>{if(e.key==="Enter") load();}} />
        <Dialog>
          <DialogTrigger asChild>
            <Button className="rounded-full bg-[#4169E1] hover:bg-[#3258cf]" data-testid="open-add-transaction">Add Transaction</Button>
          </DialogTrigger>
          <DialogContent className="rounded-2xl">
            <DialogHeader><DialogTitle>Add Transaction</DialogTitle></DialogHeader>
            <div className="grid gap-3">
              <Input data-testid="tx-title-input" placeholder="Title" value={form.title} onChange={(e)=> setForm({...form, title:e.target.value})} />
              <Input data-testid="tx-amount-input" type="number" placeholder="Amount (₹)" value={form.amount} onChange={(e)=> setForm({...form, amount: parseFloat(e.target.value||0)})} />
              <Select value={form.type} onValueChange={(v)=> setForm({...form, type:v})}>
                <SelectTrigger data-testid="tx-type-select"><SelectValue placeholder="Type" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="expense">Expense</SelectItem>
                  <SelectItem value="income">Income</SelectItem>
                  <SelectItem value="transfer">Transfer</SelectItem>
                </SelectContent>
              </Select>
              <Select value={form.from_account_id} onValueChange={(v)=> setForm({...form, from_account_id:v})}>
                <SelectTrigger data-testid="tx-account-select"><SelectValue placeholder="From account" /></SelectTrigger>
                <SelectContent>
                  {accounts.map((a)=> (<SelectItem key={a.id} value={a.id}>{a.name}</SelectItem>))}
                </SelectContent>
              </Select>
              <Select value={form.category_id} onValueChange={(v)=> setForm({...form, category_id:v})}>
                <SelectTrigger data-testid="tx-category-select"><SelectValue placeholder="Category (optional)" /></SelectTrigger>
                <SelectContent>
                  {cats.map((c)=> (<SelectItem key={c.id} value={c.id}>{c.name}</SelectItem>))}
                </SelectContent>
              </Select>
              <Input data-testid="tx-note-input" placeholder="Note" value={form.note} onChange={(e)=> setForm({...form, note:e.target.value})} />
              <div className="grid gap-2">
                <Input data-testid="tx-friend-email-input" placeholder="Friend email (optional)" value={form.friend_email} onChange={(e)=> setForm({...form, friend_email:e.target.value})} />
                <label className="text-sm flex items-center gap-2"><input type="checkbox" checked={form.sendRequest} onChange={(e)=> setForm({...form, sendRequest:e.target.checked})} data-testid="tx-send-request-checkbox"/> Send as IOU request</label>
              </div>
              <Button onClick={createTx} className="rounded-full bg-[#4169E1] hover:bg-[#3258cf]" data-testid="tx-submit-button">Save</Button>
            </div>
          </DialogContent>
        </Dialog>
      </CardContent></Card>
      <div className="space-y-2" data-testid="transactions-list">
        {items.map((t)=> {
          const openShares = (t.owes || []).filter((oe)=> oe.status === "open");
          const shareLabel = t.viewer_role === "participant"
            ? (t.viewer_share_status === "open" ? `You owe ${formatINR(t.viewer_share_amount || 0)}` : "Your share settled")
            : (t.viewer_share_amount ? `${t.viewer_share_status === "open" ? "Collect" : t.viewer_share_status === "mixed" ? "Partial" : "All settled"}` : null);
          return (
            <div key={t.id} className="p-4 rounded-xl border card-hover flex flex-col gap-2" data-testid={`transactions-item-${t.id}`}>
              <div className="flex items-center justify-between gap-3">
                <div className="flex flex-col">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">{t.title}</span>
                    {shareLabel && (
                      <Badge variant={t.viewer_share_status === "open" ? "destructive" : "secondary"}>{shareLabel}</Badge>
                    )}
                  </div>
                  <span className="text-xs text-gray-500">{new Date(t.date).toLocaleString()}</span>
                  {t.viewer_role === "owner" && t.owes && t.owes.length > 0 && (
                    <span className="text-xs text-gray-500">{openShares.length} open · {t.owes.length} participants</span>
                  )}
                  {t.viewer_role === "participant" && t.viewer_share_status === "open" && (
                    <span className="text-xs text-[#DC2626]">Pending payment of {formatINR(t.viewer_share_amount || 0)}</span>
                  )}
                </div>
                <div className={t.type === "income" ? "text-[#90EE90]" : t.type === "expense" ? "text-[#DC2626]" : ""}>
                  {t.type === "income" ? "+" : t.type === "expense" ? "-" : "±"}{formatINR(t.amount)}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
