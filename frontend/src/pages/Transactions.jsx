import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export default function Transactions() {
  const [items, setItems] = useState([]);
  const [q, setQ] = useState("");

  const load = () => api.get("/transactions", { params: { q } }).then(({ data }) => setItems(data));
  useEffect(() => { load(); }, []);

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-4" data-testid="transactions-page">
      <Card className="rounded-2xl"><CardContent className="p-5 flex gap-3">
        <Input data-testid="transactions-search-input" placeholder="Search transactions" value={q} onChange={(e)=>setQ(e.target.value)} onKeyDown={(e)=>{if(e.key==="Enter") load();}} />
      </CardContent></Card>
      <div className="space-y-2" data-testid="transactions-list">
        {items.map((t)=> (
          <div key={t.id} className="flex items-center justify-between p-3 rounded-xl border" data-testid={`transactions-item-${t.id}`}>
            <div className="font-medium">{t.title}</div>
            <div>{new Date(t.date).toLocaleString()}</div>
            <div className={t.type === "income" ? "text-[#90EE90]" : t.type === "expense" ? "text-[#DC2626]" : ""}>
              {t.type === "income" ? "+" : t.type === "expense" ? "-" : "±"}${t.amount.toFixed(2)}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
