"use client";

import React, { useRef, useEffect } from "react";
import Editor, { OnMount } from "@monaco-editor/react";

interface SolidityEditorProps {
  code: string;
  onChange?: (val: string | undefined) => void;
  highlightLine?: number | null;
  readOnly?: boolean;
  height?: string;
}

export function SolidityEditor({
  code,
  onChange,
  highlightLine,
  readOnly = true,
  height = "100%",
}: SolidityEditorProps) {
  const editorRef = useRef<any>(null);

  const handleEditorDidMount: OnMount = (editor, monaco) => {
    editorRef.current = editor;

    // Define custom dark theme matching #0B0D12 / #11141B / #171B24
    monaco.editor.defineTheme("exploitDark", {
      base: "vs-dark",
      inherit: true,
      rules: [
        { token: "comment", foreground: "636D83", fontStyle: "italic" },
        { token: "keyword", foreground: "818CF8", fontStyle: "bold" },
        { token: "string", foreground: "34D399" },
        { token: "number", foreground: "F59E0B" },
        { token: "type", foreground: "60A5FA" },
      ],
      colors: {
        "editor.background": "#0E1118",
        "editor.foreground": "#F4F6FA",
        "editor.lineHighlightBackground": "#171B24",
        "editorLineNumber.foreground": "#475266",
        "editorLineNumber.activeForeground": "#818CF8",
        "editor.selectionBackground": "#28314A",
      },
    });

    monaco.editor.setTheme("exploitDark");

    if (highlightLine) {
      editor.revealLineInCenter(highlightLine);
      editor.setPosition({ lineNumber: highlightLine, column: 1 });
    }
  };

  useEffect(() => {
    if (editorRef.current && highlightLine) {
      editorRef.current.revealLineInCenter(highlightLine);
      editorRef.current.setPosition({ lineNumber: highlightLine, column: 1 });
    }
  }, [highlightLine]);

  return (
    <div className="w-full h-full border border-[#232836] rounded-md overflow-hidden bg-[#0E1118]">
      <Editor
        height={height}
        defaultLanguage="sol"
        language="sol"
        value={code}
        onChange={onChange}
        onMount={handleEditorDidMount}
        theme="vs-dark"
        options={{
          readOnly,
          minimap: { enabled: true, maxColumn: 40 },
          fontSize: 13,
          lineNumbers: "on",
          scrollBeyondLastLine: false,
          automaticLayout: true,
          fontFamily: "'Geist Mono', Menlo, Monaco, 'Courier New', monospace",
          renderLineHighlight: "all",
        }}
      />
    </div>
  );
}

