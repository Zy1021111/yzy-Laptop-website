import Link from "next/link";

export default function AboutPage() {
  return <main className="shell"><header className="header"><div className="container header-inner"><Link className="brand" href="/"><span className="brand-mark">本</span><span>本本目录</span></Link><Link className="text-link" href="/">返回首页</Link></div></header><section className="section"><div className="container"><div className="eyebrow">About the catalog</div><h1>让参数比较更清晰。</h1><p className="hero-copy">本本目录聚合结构化的笔记本参数、配置和来源信息，帮助你从实际使用场景出发做选择。</p></div></section></main>;
}
