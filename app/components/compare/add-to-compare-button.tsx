"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

const STORAGE_KEY = "laptop-compare-variants";

export function readCompareIds(): string[] {
  try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]"); } catch { return []; }
}

export default function AddToCompareButton({ variantId }: { variantId: string }) {
  const [selected, setSelected] = useState(false);
  const [count, setCount] = useState(0);
  useEffect(() => { const ids = readCompareIds(); setSelected(ids.includes(variantId)); setCount(ids.length); }, [variantId]);
  function toggle() {
    const ids = readCompareIds();
    if (!selected && ids.length >= 4) { window.alert("最多比较 4 款配置，请先移除一款"); return; }
    const next = selected ? ids.filter((id) => id !== variantId) : [...ids, variantId];
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next)); setSelected(!selected); setCount(next.length);
  }
  return <span className="compare-action"><button type="button" onClick={toggle}>{selected ? "已加入对比" : "加入对比"}</button>{count >= 2 && <Link href={`/compare?variants=${readCompareIds().join(",")}`}>查看对比 ({count})</Link>}</span>;
}
