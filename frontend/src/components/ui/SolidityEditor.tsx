"use client";

import React, { useEffect, useRef } from "react";
import Editor, { OnMount } from "@monaco-editor/react";

interface SolidityEditorProps {
  value: string;
  onChange?: (val: string | undefined) => void;
  readOnly?: boolean;
  highlightLine?: number;
  height?: string;
  className?: string;
}

export function SolidityEditor({
  value,
  onChange,
  readOnly = false,
  highlightLine,
  height = "100%",
  className = "",
}: SolidityEditorProps) {
  const updateHighlightRef = useRef<(line?: number) => void>(() => {});

  useEffect(() => {
    updateHighlightRef.current(highlightLine);
  }, [highlightLine]);

  const handleEditorDidMount: OnMount = (editor, monaco) => {
    // Define clean theme matching dark code panel
    monaco.editor.defineTheme("exploit-dark", {
      base: "vs-dark",
      inherit: true,
      rules: [
        { token: "comment", foreground: "62665E", fontStyle: "italic" },
        { token: "keyword", foreground: "B7F34A", fontStyle: "bold" },
        { token: "string", foreground: "E8A317" },
        { token: "number", foreground: "3B82F6" },
      ],
      colors: {
        "editor.background": "#1A1D15",
        "editor.foreground": "#E8E5D8",
        "editorLineNumber.foreground": "#62665E",
        "editorLineNumber.activeForeground": "#B7F34A",
        "editor.lineHighlightBackground": "#22251F",
        "editorCursor.foreground": "#B7F34A",
      },
    });
    monaco.editor.setTheme("exploit-dark");

    let decorationIds: string[] = [];
    updateHighlightRef.current = (line) => {
      const modelLineCount = editor.getModel()?.getLineCount() ?? 0;
      const validLine = line && line >= 1 && line <= modelLineCount ? line : undefined;
      const decorations = validLine
        ? [
            {
              range: new monaco.Range(validLine, 1, validLine, 1),
              options: {
                isWholeLine: true,
                className: "bg-er-danger/20 border-l-4 border-er-danger",
              },
            },
          ]
        : [];
      decorationIds = editor.deltaDecorations(decorationIds, decorations);

      if (validLine) {
        editor.revealLineInCenter(validLine);
      }
    };
    updateHighlightRef.current(highlightLine);
  };

  return (
    <div
      className={`relative border-2 border-er-border rounded-er-md overflow-hidden bg-er-code-bg ${className}`}
      style={{ height }}
    >
      <Editor
        height="100%"
        defaultLanguage="sol"
        value={value}
        onChange={onChange}
        onMount={handleEditorDidMount}
        theme="vs-dark"
        options={{
          readOnly,
          minimap: { enabled: false },
          fontSize: 13,
          lineNumbers: "on",
          scrollBeyondLastLine: false,
          fontFamily: "var(--font-jetbrains-mono), monospace",
          renderLineHighlight: "all",
          tabSize: 4,
          automaticLayout: true,
        }}
      />
    </div>
  );
}
