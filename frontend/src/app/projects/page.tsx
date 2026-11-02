"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  FolderGit2,
  Plus,
  Trash2,
  Edit2,
  FileCode2,
  Activity,
  ArrowRight,
  RefreshCw,
  FolderPlus,
} from "lucide-react";
import { Navbar } from "@/components/ui/Navbar";
import { Sidebar } from "@/components/ui/Sidebar";
import { Button } from "@/components/ui/Button";
import { Modal } from "@/components/ui/Modal";
import { api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { Project } from "@/types";

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [isCreateOpen, setIsCreateOpen] = useState(false);
  const [isEditOpen, setIsEditOpen] = useState(false);
  const [selectedProject, setSelectedProject] = useState<Project | null>(null);

  // Form states
  const [projectName, setProjectName] = useState("");
  const [projectDesc, setProjectDesc] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchProjects = async () => {
    setLoading(true);
    try {
      const data = await api.getProjects();
      setProjects(data);
    } catch (e: any) {
      setError(e.message || "Failed to load projects.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProjects();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await api.createProject(projectName, projectDesc);
      setIsCreateOpen(false);
      setProjectName("");
      setProjectDesc("");
      await fetchProjects();
    } catch (err: any) {
      alert(err.message || "Failed to create project");
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedProject) return;
    setSubmitting(true);
    try {
      await api.updateProject(selectedProject.id, projectName, projectDesc);
      setIsEditOpen(false);
      setSelectedProject(null);
      await fetchProjects();
    } catch (err: any) {
      alert(err.message || "Failed to update project");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`Are you sure you want to delete project "${name}" and all associated contracts?`)) return;
    try {
      await api.deleteProject(id);
      await fetchProjects();
    } catch (err: any) {
      alert(err.message || "Failed to delete project");
    }
  };

  const openEdit = (p: Project) => {
    setSelectedProject(p);
    setProjectName(p.name);
    setProjectDesc(p.description || "");
    setIsEditOpen(true);
  };

  return (
    <div className="min-h-screen bg-[#0B0D12] text-[#F4F6FA] flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 sm:p-8 max-w-7xl overflow-y-auto">
          {/* Header */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-6 border-b border-[#232836] gap-4">
            <div>
              <h1 className="text-xl font-bold text-[#F4F6FA] tracking-tight">
                Projects
              </h1>
              <p className="text-xs text-[#929BAA] mt-1">
                Manage your smart-contract code repositories, targets, and historical audits.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={fetchProjects}
                disabled={loading}
                className="text-xs"
              >
                <RefreshCw className={`w-3.5 h-3.5 mr-1.5 ${loading ? "animate-spin" : ""}`} />
                Refresh
              </Button>
              <Button
                size="sm"
                onClick={() => {
                  setProjectName("");
                  setProjectDesc("");
                  setIsCreateOpen(true);
                }}
                className="text-xs"
              >
                <Plus className="w-3.5 h-3.5 mr-1" />
                New Project
              </Button>
            </div>
          </div>

          {error && (
            <div className="my-4 p-3 rounded bg-red-950/40 border border-red-800/50 text-red-400 text-xs">
              {error}
            </div>
          )}

          {/* Projects List */}
          {projects.length === 0 && !loading ? (
            <div className="mt-12 py-16 text-center border border-dashed border-[#232836] rounded-lg bg-[#11141B]/40">
              <FolderPlus className="w-10 h-10 text-[#929BAA] mx-auto mb-3 opacity-50" />
              <h3 className="text-sm font-semibold text-[#F4F6FA]">No projects found</h3>
              <p className="text-xs text-[#929BAA] mt-1 max-w-sm mx-auto">
                Create a project to organize your smart contracts, audit configurations, and findings.
              </p>
              <Button
                size="sm"
                onClick={() => setIsCreateOpen(true)}
                className="mt-4 text-xs"
              >
                <Plus className="w-3.5 h-3.5 mr-1" />
                Create First Project
              </Button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 mt-6">
              {projects.map((proj) => (
                <div
                  key={proj.id}
                  className="bg-[#11141B] border border-[#232836] rounded-lg p-5 flex flex-col justify-between hover:border-[#2F374A] transition-colors"
                >
                  <div>
                    <div className="flex items-start justify-between gap-3 mb-2">
                      <div className="flex items-center gap-2">
                        <FolderGit2 className="w-4 h-4 text-indigo-400 shrink-0" />
                        <h3 className="text-sm font-semibold text-[#F4F6FA] truncate">
                          {proj.name}
                        </h3>
                      </div>
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => openEdit(proj)}
                          className="p-1 text-[#929BAA] hover:text-[#F4F6FA] rounded hover:bg-[#171B24] transition-colors"
                          title="Edit project"
                        >
                          <Edit2 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleDelete(proj.id, proj.name)}
                          className="p-1 text-[#929BAA] hover:text-red-400 rounded hover:bg-[#171B24] transition-colors"
                          title="Delete project"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                    <p className="text-xs text-[#929BAA] line-clamp-2 min-h-[2rem]">
                      {proj.description || "No description provided."}
                    </p>
                  </div>

                  <div className="mt-5 pt-4 border-t border-[#232836] flex items-center justify-between text-xs">
                    <div className="flex items-center gap-3 text-[#929BAA]">
                      <span className="flex items-center gap-1 font-mono">
                        <FileCode2 className="w-3.5 h-3.5" /> {proj.contract_count}
                      </span>
                      <span className="flex items-center gap-1 font-mono">
                        <Activity className="w-3.5 h-3.5" /> {proj.analysis_count}
                      </span>
                    </div>

                    <Link
                      href={`/workspace?projectId=${proj.id}`}
                      className="text-xs font-medium text-indigo-400 hover:text-indigo-300 inline-flex items-center gap-1"
                    >
                      Open Workspace <ArrowRight className="w-3 h-3" />
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Create Modal */}
          <Modal
            isOpen={isCreateOpen}
            onClose={() => setIsCreateOpen(false)}
            title="Create New Project"
            description="Set up a container for your Solidity contracts and security analyses."
          >
            <form onSubmit={handleCreate} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                  Project Name
                </label>
                <input
                  type="text"
                  required
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  placeholder="e.g., Uniswap V4 Hooks, Vault Router"
                  className="w-full bg-[#171B24] border border-[#232836] rounded-md px-3 py-2 text-sm text-[#F4F6FA] placeholder-[#475266] focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                  Description (Optional)
                </label>
                <textarea
                  rows={3}
                  value={projectDesc}
                  onChange={(e) => setProjectDesc(e.target.value)}
                  placeholder="Scope details, target protocol versions, or audit goals..."
                  className="w-full bg-[#171B24] border border-[#232836] rounded-md px-3 py-2 text-sm text-[#F4F6FA] placeholder-[#475266] focus:outline-none focus:border-indigo-500 resize-none"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setIsCreateOpen(false)}
                >
                  Cancel
                </Button>
                <Button type="submit" isLoading={submitting}>
                  Create Project
                </Button>
              </div>
            </form>
          </Modal>

          {/* Edit Modal */}
          <Modal
            isOpen={isEditOpen}
            onClose={() => setIsEditOpen(false)}
            title="Update Project"
            description="Modify project details and metadata."
          >
            <form onSubmit={handleUpdate} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                  Project Name
                </label>
                <input
                  type="text"
                  required
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  className="w-full bg-[#171B24] border border-[#232836] rounded-md px-3 py-2 text-sm text-[#F4F6FA] focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-[#929BAA] mb-1.5">
                  Description
                </label>
                <textarea
                  rows={3}
                  value={projectDesc}
                  onChange={(e) => setProjectDesc(e.target.value)}
                  className="w-full bg-[#171B24] border border-[#232836] rounded-md px-3 py-2 text-sm text-[#F4F6FA] focus:outline-none focus:border-indigo-500 resize-none"
                />
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setIsEditOpen(false)}
                >
                  Cancel
                </Button>
                <Button type="submit" isLoading={submitting}>
                  Save Changes
                </Button>
              </div>
            </form>
          </Modal>
        </main>
      </div>
    </div>
  );
}

