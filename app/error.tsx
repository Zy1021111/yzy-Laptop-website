"use client";

export default function GlobalError({ reset }: { reset: () => void }) {
  return <main className="shell"><section className="section"><div className="container card"><h1>页面暂时不可用</h1><p className="section-subtitle">服务请求失败，请稍后重试。</p><button type="button" onClick={reset}>重试</button></div></section></main>;
}
