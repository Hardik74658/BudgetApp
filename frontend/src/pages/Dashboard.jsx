import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { formatINR } from "@/lib/money";

export default function Dashboard() {
  const [data, setData] = useState(null);

  useEffect(() => {
    api.get("/dashboard").then(({ data }) => setData(data));
  }, []);

  if (!data) return <div className="max-w-6xl mx-auto p-4">Loading…</div>;

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-6" data-testid="dashboard-page">
      <div className="grid md:grid-cols-3 gap-4">
        <Card className="rounded-2xl card-hover"><CardContent className="p-5"><div className="text-sm text-gray-500">Total Balance</div><div className="text-3xl font-semibold" data-testid="dashboard-total-balance">{formatINR(data.total_balance)}</div></CardContent></Card>
        <Card className="rounded-2xl card-hover"><CardContent className="p-5"><div className="text-sm text-gray-500">Owed to you</div><div className="text-3xl font-semibold text-[#90EE90]" data-testid="dashboard-owed-to-you">{formatINR(data.owed_to_you)}</div></CardContent></Card>
        <Card className="rounded-2xl card-hover"><CardContent className="p-5"><div className="text-sm text-gray-500">You owe</div><div className="text-3xl font-semibold text-[#DC2626]" data-testid="dashboard-you-owe">{formatINR(data.you_owe)}</div></CardContent></Card>
      </div>
      <Card className="rounded-2xl card-hover">
        <CardContent className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-semibold" data-testid="dashboard-last5-title">Last 5 transactions</h3>
          </div>
          <div className="space-y-2" data-testid="dashboard-last5-list">
            {data.last5.map((t) => {
              const shareLabel = t.viewer_role === "participant"
                ? (t.viewer_share_status === "open" ? `You owe ${formatINR(t.viewer_share_amount || 0)}` : "Shared · settled")
                : (t.viewer_share_amount ? `${t.viewer_share_status === "open" ? "Collect" : t.viewer_share_status === "mixed" ? "Partial" : "Settled"}` : null);
              return (
                <div key={t.id} className="flex items-center justify-between p-3 rounded-xl border" data-testid={`dashboard-last5-item-${t.id}`}>
                  <div className="flex items-center gap-3">
                    <div className="h-9 w-9 rounded-full bg-[#4169E1]/10" />
                    <div>
                      <div className="font-medium">{t.title}</div>
                      <div className="text-xs text-gray-500">{new Date(t.date).toLocaleString()}</div>
                      {shareLabel && <div className="text-xs mt-1 text-[#DC2626]">{shareLabel}</div>}
                    </div>
                  </div>
                  <div className={t.type === "income" ? "text-[#90EE90]" : t.type === "expense" ? "text-[#DC2626]" : ""}>
                    {t.type === "income" ? "+" : t.type === "expense" ? "-" : "±"}{formatINR(t.amount)}
                  </div>
                  {t.category_id && <Badge className="rounded-full">{t.category_id.slice(0,6)}</Badge>}
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
