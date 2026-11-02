import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ExploitReplay | Smart Contract Security Investigation Platform",
  description: "Evidence-based smart contract security investigation combining static analysis, historical exploit intelligence, and controlled testing.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark h-full">
      <body className="min-h-full flex flex-col bg-[#0B0D12] text-[#F4F6FA] antialiased">
        {children}
      </body>
    </html>
  );
}
