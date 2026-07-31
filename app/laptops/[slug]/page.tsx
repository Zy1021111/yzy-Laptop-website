import Link from "next/link";
import { notFound } from "next/navigation";

type Laptop = { name: string; brand: { name: string }; category: string; status: string; image_urls: string[]; variants: Record<string, unknown>[] };

async function getLaptop(slug: string): Promise<Laptop | null> {
  const base = process.env.API_INTERNAL_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
  try {
    const response = await fetch(`${base}/api/v1/laptops/${encodeURIComponent(slug)}`, { cache: "no-store" });
    if (!response.ok) return null;
    return response.json() as Promise<Laptop>;
  } catch {
    return null;
  }
}

export default async function LaptopDetailPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const laptop = await getLaptop(slug);
  if (!laptop) notFound();
  return <main className="shell"><header className="header"><div className="container header-inner"><Link className="brand" href="/"><span className="brand-mark">本</span><span>本本目录</span></Link><Link className="text-link" href="/laptops">返回目录</Link></div></header><section className="section"><div className="container">{laptop ? <><div className="eyebrow">{laptop.brand.name} · {laptop.category}</div><h1>{laptop.name}</h1><p className="section-subtitle">状态：{laptop.status}</p><div className="card"><h2>规格配置</h2><p className="section-subtitle">已收录 {laptop.variants.length} 个配置。</p><pre>{JSON.stringify(laptop.variants, null, 2)}</pre></div></> : <div className="card"><h1>未找到该型号</h1><p className="section-subtitle">请求的型号可能尚未收录。</p></div>}</div></section></main>;
}
