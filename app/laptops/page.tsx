import Link from "next/link";

type Laptop = {
  id: string;
  slug: string;
  name: string;
  brand: { name: string; slug: string };
  category: string;
  status: string;
  updated_at: string;
};

type LaptopResponse = { items: Laptop[]; pagination: { total: number } };

async function getLaptops(): Promise<LaptopResponse> {
  const base = process.env.API_INTERNAL_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
  try {
    const response = await fetch(`${base}/api/v1/laptops?page_size=24`, { cache: "no-store" });
    if (!response.ok) throw new Error("API request failed");
    return response.json() as Promise<LaptopResponse>;
  } catch {
    return { items: [], pagination: { total: 0 } };
  }
}

export default async function LaptopsPage() {
  const data = await getLaptops();
  return (
    <main className="shell">
      <header className="header"><div className="container header-inner">
        <Link className="brand" href="/"><span className="brand-mark">本</span><span>本本目录</span></Link>
        <nav className="nav" aria-label="主导航"><Link href="/laptops">笔记本</Link><Link href="/brands">品牌</Link><Link href="/about">关于</Link></nav>
      </div></header>
      <section className="section"><div className="container">
        <div className="section-heading"><div><h1>笔记本目录</h1><p className="section-subtitle">共 {data.pagination.total} 台可查询设备。</p></div><Link className="text-link" href="/">返回首页</Link></div>
        {data.items.length === 0 ? <div className="card"><h2>暂无目录数据</h2><p className="section-subtitle">请确认 API 服务已启动并完成种子数据导入。</p></div> : <div className="grid">{data.items.map((item) => <Link className="card laptop-card" href={`/laptops/${item.slug}`} key={item.id}><div className="laptop-image" aria-hidden="true">▱</div><h2>{item.name}</h2><div className="spec-line">{item.brand.name} · {item.category}</div><div className="spec-line">状态：{item.status}</div></Link>)}</div>}
      </div></section>
    </main>
  );
}
