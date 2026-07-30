import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "本本目录 | 笔记本电脑参数目录", template: "%s | 本本目录" },
  description: "按真实参数、品牌和场景查找适合你的笔记本电脑。",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="zh-CN"><body>{children}</body></html>;
}
