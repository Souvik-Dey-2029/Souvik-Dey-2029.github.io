-- ExploitReplay: Foundational Database Schema
-- Compatible with Supabase PostgreSQL and Row Level Security (RLS)

-- 1. Enable UUID Extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 2. Profiles Table (extends Supabase auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT,
    avatar_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 3. Projects Table
CREATE TABLE IF NOT EXISTS public.projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 4. Contracts Table
CREATE TABLE IF NOT EXISTS public.contracts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    compiler_version TEXT NOT NULL DEFAULT '0.8.20',
    source_code TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 5. Analyses Table
CREATE TABLE IF NOT EXISTS public.analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    contract_id UUID NOT NULL REFERENCES public.contracts(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    analysis_type TEXT NOT NULL DEFAULT 'quick' CHECK (analysis_type IN ('quick', 'deep', 'historical_exploit_replay')),
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 6. Analysis Jobs Table (Asynchronous Worker Foundation)
CREATE TABLE IF NOT EXISTS public.analysis_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID NOT NULL REFERENCES public.analyses(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'processing', 'completed', 'failed')),
    progress INTEGER NOT NULL DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
    current_stage TEXT NOT NULL DEFAULT 'initializing',
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 7. Findings Table
CREATE TABLE IF NOT EXISTS public.findings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID NOT NULL REFERENCES public.analyses(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    vulnerability_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'medium', 'low', 'informational')),
    description TEXT NOT NULL,
    file_path TEXT NOT NULL,
    line_number INTEGER,
    verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK (verification_status IN ('unverified', 'verified', 'disproved', 'needs_review')),
    attack_preconditions TEXT,
    remediation_guidance TEXT,
    historical_reference TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_projects_user_id ON public.projects(user_id);
CREATE INDEX IF NOT EXISTS idx_contracts_project_id ON public.contracts(project_id);
CREATE INDEX IF NOT EXISTS idx_analyses_project_id ON public.analyses(project_id);
CREATE INDEX IF NOT EXISTS idx_analyses_contract_id ON public.analyses(contract_id);
CREATE INDEX IF NOT EXISTS idx_findings_analysis_id ON public.findings(analysis_id);
CREATE INDEX IF NOT EXISTS idx_findings_severity ON public.findings(severity);
CREATE INDEX IF NOT EXISTS idx_analysis_jobs_analysis_id ON public.analysis_jobs(analysis_id);

-- Enable Row Level Security (RLS) on all tables
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.contracts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.analysis_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.findings ENABLE ROW LEVEL SECURITY;

-- 8. Row Level Security Policies

-- Profiles: Users can select and update their own profile
CREATE POLICY "Users can view own profile"
    ON public.profiles FOR SELECT
    USING (auth.uid() = id);

CREATE POLICY "Users can update own profile"
    ON public.profiles FOR UPDATE
    USING (auth.uid() = id);

-- Projects: Users can manage projects they own
CREATE POLICY "Users can view own projects"
    ON public.projects FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own projects"
    ON public.projects FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own projects"
    ON public.projects FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own projects"
    ON public.projects FOR DELETE
    USING (auth.uid() = user_id);

-- Contracts: Accessible if user owns the project
CREATE POLICY "Users can view project contracts"
    ON public.contracts FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM public.projects
        WHERE public.projects.id = public.contracts.project_id
        AND public.projects.user_id = auth.uid()
    ));

CREATE POLICY "Users can insert project contracts"
    ON public.contracts FOR INSERT
    WITH CHECK (EXISTS (
        SELECT 1 FROM public.projects
        WHERE public.projects.id = public.contracts.project_id
        AND public.projects.user_id = auth.uid()
    ));

CREATE POLICY "Users can delete project contracts"
    ON public.contracts FOR DELETE
    USING (EXISTS (
        SELECT 1 FROM public.projects
        WHERE public.projects.id = public.contracts.project_id
        AND public.projects.user_id = auth.uid()
    ));

-- Analyses: Accessible if user owns the project
CREATE POLICY "Users can view project analyses"
    ON public.analyses FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM public.projects
        WHERE public.projects.id = public.analyses.project_id
        AND public.projects.user_id = auth.uid()
    ));

CREATE POLICY "Users can create project analyses"
    ON public.analyses FOR INSERT
    WITH CHECK (EXISTS (
        SELECT 1 FROM public.projects
        WHERE public.projects.id = public.analyses.project_id
        AND public.projects.user_id = auth.uid()
    ));

-- Analysis Jobs: Accessible via parent analysis project ownership
CREATE POLICY "Users can view project analysis jobs"
    ON public.analysis_jobs FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM public.analyses
        JOIN public.projects ON public.projects.id = public.analyses.project_id
        WHERE public.analyses.id = public.analysis_jobs.analysis_id
        AND public.projects.user_id = auth.uid()
    ));

-- Findings: Accessible via parent analysis project ownership
CREATE POLICY "Users can view analysis findings"
    ON public.findings FOR SELECT
    USING (EXISTS (
        SELECT 1 FROM public.analyses
        JOIN public.projects ON public.projects.id = public.analyses.project_id
        WHERE public.analyses.id = public.findings.analysis_id
        AND public.projects.user_id = auth.uid()
    ));

-- 9. Automatic Profile Creation on Supabase Auth Signup Trigger
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, full_name, avatar_url)
    VALUES (
        new.id,
        new.raw_user_meta_data->>'full_name',
        new.raw_user_meta_data->>'avatar_url'
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();

