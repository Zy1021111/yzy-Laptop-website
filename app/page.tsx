import { ArrowRight, Cpu, Gamepad2, Laptop, Search, Sparkles } from "lucide-react";
import Link from "next/link";

const categories = [
  { label: "轻薄本", icon: Sparkles, description: "通勤与学习" },
  { label: "全能本", icon: Laptop, description: "工作与创作" },
  { label: "游戏本", icon: Gamepad2, description: "性能与游戏" },
  { label: "商务本", icon: Cpu, description: "稳定与效率" },
];

const latest = [
  { name: "ThinkBook 14+ 2024", brand: "Lenovo", specs: "Core Ultra 5 · 32GB · 1TB", price: "¥5,499 起" },
  { name: "MagicBook Pro 16", brand: "HONOR", specs: "Ryzen 7 · 32GB · 1TB", price: "¥5,999 起" },
  { name: "RedmiBook Pro 14", brand: "Xiaomi", specs: "Core Ultra 7 · 32GB · 1TB", price: "¥5,299 起" },
  { name: "Yoga Pro 14s", brand: "Lenovo", specs: "Core Ultra 9 · 32GB · 1TB", price: "¥7,999 起" },
];

export default function HomePage() {
  return <main className="shell">
    <header className="header"><div className="container header-inner">
      <Link className="brand" href="/"><span className="brand-mark">本</span><span>本本目录</span></Link>
      <nav className="nav" aria-label="主导航"><Link href="/laptops">笔记本</Link><Link href="/brands">品牌</Link><Link href="/about">关于</Link></nav>
    </div></header>

    <section className="hero"><div className="container">
      <div className="eyebrow">Laptop catalog / 2025</div>
      <h1>找到真正适合你的笔记本。</h1>
      <p className="hero-copy">整理真实、可比较的笔记本参数，让选购从“看测评”变成清晰的参数决策。</p>
      <form className="search" action="/laptops" role="search"><Search size={20} color="#8a96a9" aria-hidden="true" /><input name="q" placeholder="搜索型号、品牌或处理器…" aria-label="搜索型号、品牌或处理器" /><button type="submit">开始搜索</button></form>
    </div></section>

    <section className="section"><div className="container">
      <div className="section-heading"><div><h2>按使用场景查找</h2><p className="section-subtitle">从你要做的事开始，而不是从参数表开始。</p></div></div>
      <div className="grid">{categories.map(({ label, icon: Icon, description }) => <Link className="card category" href={`/laptops?category=${encodeURIComponent(label)}`} key={label}><Icon className="category-icon" size={22} /><span>{label}<small> · {description}</small></span></Link>)}</div>
    </div></section>

    <section className="section" style={{ background: "#f8fafc" }}><div className="container">
      <div className="section-heading"><div><h2>最近收录</h2><p className="section-subtitle">持续更新的热门型号与关键配置。</p></div><Link className="text-link" href="/laptops">查看全部 <ArrowRight size={14} style={{ verticalAlign: "-2px" }} /></Link></div>
      <div className="grid">{latest.map((item) => <Link className="card laptop-card" href={`/laptops/${item.name.toLowerCase().replaceAll(" ", "-")}`} key={item.name}><div className="laptop-image" aria-hidden="true">▱</div><h3>{item.name}</h3><div className="spec-line">{item.brand}</div><div className="spec-line">{item.specs}</div><div className="price">{item.price}</div></Link>)}</div>
    </div></section>
    <footer className="footer"><div className="container">本本目录 · 用更清晰的参数，做更确定的选择。</div></footer>
  </main>;
}
