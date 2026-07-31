import Link from "next/link";
import { notFound } from "next/navigation";
import AddToCompareButton from "../../components/compare/add-to-compare-button";

type Laptop = { name: string; brand: { name: string }; category: string; status: string; variants: Array<Record<string, unknown>> };
async function getLaptop(slug: string): Promise<Laptop | null> { const base = process.env.API_INTERNAL_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"; try { const response = await fetch(`${base}/api/v1/laptops/${encodeURIComponent(slug)}`, { cache: "no-store" }); if (!response.ok) return null; return response.json(); } catch { return null; } }

export default async function LaptopDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const laptop = await getLaptop((await params).slug); if (!laptop) notFound();
  return <main className="shell"><header className="header"><div className="container header-inner"><Link className="brand" href="/">笔记本目录</Link><Link className="text-link" href="/laptops">返回目录</Link></div></header><section className="section"><div className="container"><div className="eyebrow">{laptop.brand.name} · {laptop.category}</div><h1>{laptop.name}</h1><p className="section-subtitle">状态：{laptop.status}</p><div className="card"><h2>规格配置</h2><p className="section-subtitle">已收录 {laptop.variants.length} 个配置</p>{laptop.variants.map((variant) => <div className="compare-action" key={String(variant.id)}><span>{String(variant.variant_name || "未命名配置")}</span><AddToCompareButton variantId={String(variant.id)} /></div>)}</div></div></section></main>;
}
