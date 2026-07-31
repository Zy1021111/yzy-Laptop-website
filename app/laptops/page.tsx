import Link from "next/link";
import AddToCompareButton from "../components/compare/add-to-compare-button";

type Laptop = {
  id: string;
  slug: string;
  name: string;
  brand: { name: string; slug: string };
  category: string;
  status: string;
  variant_ids: string[];
};
type LaptopResponse = {
  items: Laptop[];
  pagination: { page: number; page_size: number; total: number; total_pages: number };
};
type SearchParams = Record<string, string | string[] | undefined>;

const categories = ["轻薄本", "全能本", "游戏本", "商务本"];

function one(value: string | string[] | undefined) {
  return Array.isArray(value) ? value[0] : value;
}

async function getLaptops(params: SearchParams): Promise<LaptopResponse> {
  const base = process.env.API_INTERNAL_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
  const query = new URLSearchParams({ page_size: "12" });
  for (const key of ["q", "sort", "page", "brand", "category"]) {
    const value = one(params[key]);
    if (value) query.set(key, value);
  }
  try {
    const response = await fetch(`${base}/api/v1/laptops?${query}`, { cache: "no-store" });
    if (!response.ok) throw new Error("API request failed");
    return response.json();
  } catch {
    return { items: [], pagination: { page: Number(query.get("page") || 1), page_size: 12, total: 0, total_pages: 0 } };
  }
}

function hrefWith(params: SearchParams, changes: Record<string, string | undefined>) {
  const next = new URLSearchParams();
  for (const key of ["q", "sort", "page", "brand", "category"]) {
    const value = one(params[key]);
    if (value) next.set(key, value);
  }
  for (const [key, value] of Object.entries(changes)) {
    if (value) next.set(key, value);
    else next.delete(key);
  }
  return { pathname: "/laptops" as const, query: Object.fromEntries(next.entries()) };
}

export default async function LaptopsPage({ searchParams }: { searchParams: Promise<SearchParams> }) {
  const params = await searchParams;
  const data = await getLaptops(params);
  const currentPage = data.pagination.page || 1;

  return <main className="shell">
    <header className="header"><div className="container header-inner">
      <Link className="brand" href="/"><span className="brand-mark">本</span><span>本本目录</span></Link>
      <nav className="nav" aria-label="主导航"><Link href="/laptops">笔记本</Link><Link href="/brands">品牌</Link><Link href="/compare">对比</Link><Link href="/about">关于</Link></nav>
    </div></header>
    <section className="section"><div className="container">
      <div className="section-heading"><div><h1>笔记本目录</h1><p className="section-subtitle">共 {data.pagination.total} 台可查询设备</p></div></div>
      <form className="catalog-filters" role="search">
        <input name="q" defaultValue={one(params.q)} placeholder="搜索型号、品牌或处理器" aria-label="搜索笔记本" />
        <select name="sort" defaultValue={one(params.sort) || "latest"} aria-label="排序方式"><option value="latest">最近更新</option><option value="price_asc">价格从低到高</option><option value="price_desc">价格从高到低</option><option value="name_asc">名称 A-Z</option></select>
        <select name="category" defaultValue={one(params.category) || ""} aria-label="使用场景"><option value="">全部场景</option>{categories.map((category) => <option key={category} value={category}>{category}</option>)}</select>
        <button type="submit">筛选</button>
      </form>
      {data.items.length === 0 ? <div className="card empty-state"><h2>暂无目录数据</h2><p className="section-subtitle">请调整筛选条件，或确认 API 服务已启动并完成数据导入。</p><Link className="text-link" href="/laptops">清除筛选</Link></div> : <>
        <div className="grid">{data.items.map((item) => <article className="card laptop-card" key={item.id}><Link href={`/laptops/${item.slug}`}><div className="laptop-image" aria-hidden="true">⌁</div><h2>{item.name}</h2><div className="spec-line">{item.brand.name} · {item.category}</div><div className="spec-line">状态：{item.status}</div></Link>{item.variant_ids.slice(0, 1).map((variantId) => <AddToCompareButton key={variantId} variantId={variantId} />)}</article>)}</div>
        <nav className="pagination" aria-label="目录分页"><span>第 {currentPage} / {Math.max(data.pagination.total_pages, 1)} 页</span><span className="pagination-links">{currentPage > 1 && <Link className="text-link" href={hrefWith(params, { page: String(currentPage - 1) })}>上一页</Link>}{currentPage < data.pagination.total_pages && <Link className="text-link" href={hrefWith(params, { page: String(currentPage + 1) })}>下一页</Link>}</span></nav>
      </>}
    </div></section>
  </main>;
}
