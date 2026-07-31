"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return <main className="shell"><section className="section"><div className="container card"><h1>目录暂时不可用</h1><p className="section-subtitle">API 请求失败，请稍后重试。</p><button type="button" onClick={reset}>重试</button></div></section></main>;
}
