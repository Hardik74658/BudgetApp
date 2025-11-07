import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function Owes() {
  const [balances, setBalances] = useState({ owed_to_you: 0, you_owe: 0 });
  const [txs, setTxs] = useState([]);

  const load = async () => {
    const [{ data: pb }, { data: items }] = await Promise.all([
      api.get("/balances/peers"),
      api.get("/transactions", { params: { limit: 100 } }),
    ]);
    setBalances(pb);
    setTxs(items.filter((t)=> (t.owes||[]).length>0));
  };

  useEffect(()=>{ load(); },[]);

  const settle = async (transaction_id) => {
    await api.post("/settle", { transaction_id });
    toast.success("Settled");
    load();
  };

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-6" data-testid="owes-page">
      <div className="grid md:grid-cols-2 gap-4">
        <Card className="rounded-2xl"><CardContent className="p-5"><div className="text-sm text-gray-500">Owed to you</div><div className="text-3xl font-semibold text-[#90EE90]" data-testid="owes-owed-to-you">${balances.owed_to_you.toFixed(2)}</div></CardContent></Card>
        <Card className="rounded-2xl"><CardContent className="p-5"><div className="text-sm text-gray-500">You owe</div><div className="text-3xl font-semibold text-[#DC2626]" data-testid="owes-you-owe">${balances.you_owe.toFixed(2)}</div></CardContent></Card>
      </div>

      <Card className="rounded-2xl"><CardContent className="p-5 space-y-3">
        <h3 className="font-semibold" data-testid="owes-list-title">IOUs</h3>
        <div className="space-y-2" data-testid="owes-list">
          {txs.map((t)=> (
            <div key={t.id} className="flex items-center justify-between p-3 rounded-xl border" data-testid={`owe-item-${t.id}`}>
              <div>
                <div className="font-medium">{t.title}</div>
                <div className="text-xs text-gray-500">{(t.owes||[]).filter(o=>o.status==="open").length} open</div>
              </div>
              <Button onClick={()=>settle(t.id)} className="rounded-full bg-[#4169E1] hover:bg-[#3258cf]" data-testid={`settle-button-${t.id}`}>Settle</Button>
            </div>
          ))}
        </div>
      </CardContent></Card>
    </div>
  );
}
