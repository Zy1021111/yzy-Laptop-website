import Link from "next/link";

type Brand = { id: string; name: string; slug: string };
type BrandResponse = { items: Brand[] };

async function getBrands(): Promise<BrandResponse> {
  const base = process.env.API_INTERNAL_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
  try {
    const response = await fetch(`${base}/api/v1/brands`, { cache: "no-store" });
    if (!response.ok) throw new Error("API request failed");
    return response.json() as Promise<BrandResponse>;
  } catch {
    return { items: [] };
  }
}

export default async function BrandsPage() {
  const data = await getBrands();
  return (
    <main className="shell"><header className="header"><div className="container header-inner"><Link className="brand" href="/"><span className="brand-mark">本</span><span>本本目录</span></Link><nav className="nav" aria-label="主导航"><Link href="/laptops">笔记本</Link><Link href="/brands">品牌</Link></nav></div></header>
      <section className="section"><div className="container"><div className="section-heading"><div><h1>品牌</h1><p className="section-subtitle">按品牌浏览目录。</p></div></div>{data.items.length === 0 ? <div className="card"><h2>暂无品牌数据</h2><p className="section-subtitle">请确认 API 服务已启动并完成种子数据导入。</p></div> : <div className="grid">{data.items.map((brand) => <Link className="card category" href={`/laptops?brand=${brand.slug}`} key={brand.id}><h2>{brand.name}</h2><span className="section-subtitle">查看该品牌型号 <span aria-hidden="true">→</span></span></Link>)}</div>}</div></section>
    </main>
  );
}
