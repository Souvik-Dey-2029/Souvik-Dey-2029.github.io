"use client";

import React, { useEffect } from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: React.ReactNode;
  className?: string;
}

export function Modal({
  isOpen,
  onClose,
  title,
  description,
  children,
  className,
}: ModalProps) {
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    if (isOpen) {
      document.body.style.overflow = "hidden";
      window.addEventListener("keydown", handleKeyDown);
    }
    return () => {
      document.body.style.overflow = "unset";
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm animate-in fade-in duration-150">
      <div
        className={cn(
          "w-full max-w-lg bg-[#11141B] border border-[#232836] rounded-lg shadow-2xl p-6 relative flex flex-col max-h-[90vh]",
          className
        )}
      >
        <div className="flex items-start justify-between pb-4 border-b border-[#232836]">
          <div>
            <h2 className="text-lg font-semibold text-[#F4F6FA]">{title}</h2>
            {description && (
              <p className="text-sm text-[#929BAA] mt-1">{description}</p>
            )}
          </div>
          <button
            onClick={onClose}
            className="text-[#929BAA] hover:text-[#F4F6FA] p-1 rounded-md transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="pt-4 overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}

