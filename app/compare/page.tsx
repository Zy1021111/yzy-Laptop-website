import Link from "next/link";
import CompareTable from "../components/compare/compare-table";

type Item = { variant_id: string; product: { name: string; brand: string }; variant_name: string; specs: Record<string, unknown>; price_summary: { current_lowest_price: string | null; lowest_price_30d: string | null }; offers: { source_name: string; price: string | null; availability: string; is_stale: boolean }[] };
type Response = { items: Item[]; invalid_variant_ids: string[] };
async function getData(ids: string[]): Promise<Response> {
  const base = process.env.API_INTERNAL_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
  const query = ids.map((id) => `variant_id=${encodeURIComponent(id)}`).join("&");
  const response = await fetch(`${base}/api/v1/compare?${query}`, { cache: "no-store" });
  if (!response.ok) throw new Error("compare request failed");
  return response.json();
}
export default async function ComparePage({ searchParams }: { searchParams: Promise<{ variants?: string }> }) {
  const params = await searchParams; const ids = (params.variants || "").split(",").map((id) => id.trim()).filter(Boolean);
  if (ids.length < 2) return <EmptyState message={ids.length ? "至少选择 2 款配置" : "先从产品页面加入 2 款配置"} />;
  if (ids.length > 4) return <EmptyState message="最多比较 4 款配置" />;
  const data = await getData(ids);
  return <main className="shell"><header className="header"><div className="container header-inner"><Link className="brand" href="/">笔记本目录</Link><Link className="text-link" href="/laptops">返回目录</Link></div></header><section className="section"><div className="container"><div className="section-heading"><div><div className="eyebrow">Compare variants</div><h1>配置对比</h1><p className="section-subtitle">已选 {data.items.length} 款具体配置；差异只表示参数不同，不代表综合推荐。</p></div></div>{data.invalid_variant_ids.length > 0 && <div className="card compare-warning">以下配置不存在、已下架或不可公开：{data.invalid_variant_ids.join(", ")}。请移除失效项。</div>}{data.items.length >= 2 ? <CompareTable items={data.items} /> : <EmptyState message="有效配置不足 2 款，请返回产品页面重新选择" />}</div></section></main>;
}
function EmptyState({ message }: { message: string }) { return <main className="shell"><section className="section"><div className="container card"><h1>还不能开始对比</h1><p className="section-subtitle">{message}</p><Link className="text-link" href="/laptops">去选择配置</Link></div></section></main>; }
