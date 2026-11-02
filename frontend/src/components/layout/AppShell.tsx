"use client";

import React from "react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import SecurityDataField from "@/components/background/SecurityDataField";
import CustomCursor from "@/components/background/CustomCursor";

interface AppShellProps {
  children: React.ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="min-h-screen bg-er-bg text-er-text flex flex-col relative selection:bg-er-accent selection:text-er-text">
      {/* Security Data Reveal Field & Magnetic Custom Cursor */}
      <SecurityDataField />
      <CustomCursor />
      
      <Navbar />
      <div className="flex flex-1 relative z-10">
        <Sidebar />
        <main className="flex-1 p-6 md:p-8 overflow-y-auto max-w-7xl mx-auto w-full">
          {children}
        </main>
      </div>
    </div>
  );
}
