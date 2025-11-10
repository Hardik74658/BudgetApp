import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import { formatINR } from "@/lib/money";

export default function Owes() {
  const [balances, setBalances] = useState({ owed_to_you: 0, you_owe: 0 });
  const [txs, setTxs] = useState([]);
  const [requests, setRequests] = useState({ incoming: [], outgoing: [], edit_incoming: [], edit_outgoing: [] });

  const load = async () => {
    const [{ data: pb }, { data: items }, { data: reqs }] = await Promise.all([
      api.get("/balances/peers"),
      api.get("/transactions", { params: { limit: 100 } }),
      api.get("/requests"),
    ]);
    setBalances(pb);
  setTxs(items.filter((t)=> (t.viewer_share_amount || (t.owes||[]).length>0)));
    setRequests(reqs);
  };

  useEffect(()=>{ load(); },[]);

  const settle = async (transaction_id) => {
    await api.post("/settle", { transaction_id });
    toast.success("Settled");
    load();
  };

  const accept = async (id) => { await api.post(`/requests/${id}/accept`); toast.success("Accepted"); load(); };
  const decline = async (id) => { await api.post(`/requests/${id}/decline`); toast.info("Declined"); load(); };

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-6" data-testid="owes-page">
      <div className="grid md:grid-cols-2 gap-4">
        <Card className="rounded-2xl card-hover"><CardContent className="p-5"><div className="text-sm text-gray-500">Owed to you</div><div className="text-3xl font-semibold text-[#90EE90]" data-testid="owes-owed-to-you">{formatINR(balances.owed_to_you)}</div></CardContent></Card>
        <Card className="rounded-2xl card-hover"><CardContent className="p-5"><div className="text-sm text-gray-500">You owe</div><div className="text-3xl font-semibold text-[#DC2626]" data-testid="owes-you-owe">{formatINR(balances.you_owe)}</div></CardContent></Card>
      </div>

      <Card className="rounded-2xl card-hover"><CardContent className="p-5 space-y-3">
        <h3 className="font-semibold" data-testid="owes-list-title">IOUs</h3>
        <div className="space-y-2" data-testid="owes-list">
          {txs.map((t)=> {
            const openShares = (t.owes||[]).filter((o)=>o.status==="open");
            const actionLabel = t.viewer_role === "participant" ? (t.viewer_share_status === "open" ? "Mark Paid" : "Done") : (t.viewer_share_status === "open" ? "Mark Collected" : t.viewer_share_status === "mixed" ? "Mark Remaining" : "All Settled");
            const canSettle = t.viewer_share_status === "open" || (t.viewer_role === "owner" && t.viewer_share_status === "mixed");
            const infoLine = t.viewer_role === "participant"
              ? (t.viewer_share_status === "open" ? `You owe ${formatINR(t.viewer_share_amount || 0)}` : `Settled share`)
              : `${openShares.length} open · ${formatINR(t.viewer_share_amount || 0)} outstanding`;
            return (
              <div key={t.id} className="flex items-center justify-between p-3 rounded-xl border" data-testid={`owe-item-${t.id}`}>
                <div>
                  <div className="font-medium">{t.title}</div>
                  <div className="text-xs text-gray-500">{infoLine}</div>
                </div>
                <Button onClick={()=>settle(t.id)} disabled={!canSettle} className={`rounded-full ${canSettle ? "bg-[#4169E1] hover:bg-[#3258cf]" : "bg-gray-300 cursor-not-allowed"}`} data-testid={`settle-button-${t.id}`}>{actionLabel}</Button>
              </div>
            );
          })}
        </div>
      </CardContent></Card>

      <Card className="rounded-2xl card-hover"><CardContent className="p-5 space-y-3">
        <h3 className="font-semibold">Requests (Incoming)</h3>
        <div className="space-y-2" data-testid="incoming-requests">
          {requests.incoming.map((r)=> (
            <div key={r.id} className="flex items-center justify-between p-3 rounded-xl border">
              <div>
                <div className="font-medium">{r.title}</div>
                <div className="text-xs text-gray-500">{formatINR(r.amount)} · {r.status}</div>
              </div>
              <div className="flex gap-2">
                {r.status === 'pending' ? (<>
                  <Button className="rounded-full bg-[#90EE90] text-black" onClick={()=>accept(r.id)} data-testid={`accept-request-${r.id}`}>Accept</Button>
                  <Button className="rounded-full bg-[#DC2626]" onClick={()=>decline(r.id)} data-testid={`decline-request-${r.id}`}>Decline</Button>
                </>) : (<span className="text-xs text-gray-500">{r.status}</span>)}
              </div>
            </div>
          ))}
        </div>
        <h3 className="font-semibold mt-6">Requests (Outgoing)</h3>
        <div className="space-y-2" data-testid="outgoing-requests">
          {requests.outgoing.map((r)=> (
            <div key={r.id} className="flex items-center justify-between p-3 rounded-xl border">
              <div>
                <div className="font-medium">{r.title}</div>
                <div className="text-xs text-gray-500">{formatINR(r.amount)} · {r.status}</div>
              </div>
            </div>
          ))}
        </div>
      </CardContent></Card>
    </div>
  );
}
