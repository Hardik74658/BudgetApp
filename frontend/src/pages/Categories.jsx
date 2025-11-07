import { useEffect, useState } from "react";
import api from "@/lib/api";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { toast } from "sonner";

export default function Categories() {
  const [cats, setCats] = useState([]);
  const [name, setName] = useState("");

  const load = () => api.get("/categories").then(({ data }) => setCats(data));
  useEffect(() => { load(); }, []);

  const add = async () => {
    if (!name.trim()) return;
    await api.post("/categories", { name });
    toast.success("Category added");
    setName("");
    load();
  };

  return (
    <div className="max-w-6xl mx-auto p-4 space-y-6" data-testid="categories-page">
      <Card className="rounded-2xl"><CardContent className="p-5 flex gap-3">
        <Input data-testid="category-name-input" placeholder="New category name" value={name} onChange={(e)=>setName(e.target.value)} />
        <Button onClick={add} className="rounded-full bg-[#4169E1] hover:bg-[#3258cf]" data-testid="add-category-button">Add</Button>
      </CardContent></Card>
      <div className="grid md:grid-cols-3 gap-4" data-testid="categories-list">
        {cats.map((c)=> (
          <Card key={c.id} className="rounded-2xl"><CardContent className="p-5">{c.name}</CardContent></Card>
        ))}
      </div>
    </div>
  );
}
