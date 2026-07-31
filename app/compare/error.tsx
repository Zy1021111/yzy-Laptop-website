"use client";
export default function Error({ reset }: { reset: () => void }) { return <main className="shell"><section className="section"><div className="container card"><h1>对比数据加载失败</h1><p>请求失败，请重试；不能将失败结果当作空对比。</p><button type="button" onClick={reset}>重试</button></div></section></main>; }
