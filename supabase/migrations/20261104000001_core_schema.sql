-- Migration: 20261104000001_core_schema.sql
-- Description: Core ExploitReplay schema with strict Row Level Security (RLS)

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Profiles (linked to auth.users)
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT,
    full_name TEXT,
    avatar_url TEXT,
    role TEXT NOT NULL DEFAULT 'auditor' CHECK (role IN ('auditor', 'admin', 'analyst')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 2. Projects
CREATE TABLE IF NOT EXISTS public.projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    repository_url TEXT,
    default_branch TEXT NOT NULL DEFAULT 'main',
    language TEXT NOT NULL DEFAULT 'solidity',
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 3. Contracts
CREATE TABLE IF NOT EXISTS public.contracts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    contract_name TEXT NOT NULL,
    file_name TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    solidity_version TEXT NOT NULL DEFAULT '0.8.20',
    source_hash TEXT,
    source_size BIGINT,
    source_code TEXT,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 4. Analyses
CREATE TABLE IF NOT EXISTS public.analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    contract_id UUID NOT NULL REFERENCES public.contracts(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    analysis_type TEXT NOT NULL DEFAULT 'quick' CHECK (analysis_type IN ('quick', 'deep', 'historical_exploit_replay')),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    summary TEXT,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 5. Findings
CREATE TABLE IF NOT EXISTS public.findings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID NOT NULL REFERENCES public.analyses(id) ON DELETE CASCADE,
    contract_id UUID NOT NULL REFERENCES public.contracts(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    vulnerability_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('critical', 'high', 'medium', 'low', 'informational')),
    description TEXT NOT NULL,
    source_location TEXT,
    line_start INTEGER,
    line_end INTEGER,
    evidence TEXT,
    recommendation TEXT,
    confidence REAL DEFAULT 1.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 6. Exploit Incidents (Curated Web3 exploit corpus)
CREATE TABLE IF NOT EXISTS public.exploit_incidents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    protocol TEXT NOT NULL,
    incident_date TIMESTAMPTZ,
    vulnerability_type TEXT NOT NULL,
    attack_description TEXT NOT NULL,
    root_cause TEXT NOT NULL,
    affected_contract TEXT,
    transaction_hash TEXT,
    impact_summary TEXT,
    loss_amount_usd TEXT,
    exploit_preconditions TEXT,
    vulnerable_code_snippet TEXT,
    fixed_code_snippet TEXT,
    mitigation TEXT NOT NULL,
    test_harness_template TEXT,
    reference_urls TEXT,
    harness_status TEXT NOT NULL DEFAULT 'verified',
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 7. Test Executions (Foundry / EVM execution traces)
CREATE TABLE IF NOT EXISTS public.test_executions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    analysis_id UUID NOT NULL REFERENCES public.analyses(id) ON DELETE CASCADE,
    finding_id UUID NOT NULL REFERENCES public.findings(id) ON DELETE CASCADE,
    incident_id UUID REFERENCES public.exploit_incidents(id) ON DELETE SET NULL,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    execution_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (execution_status IN ('PENDING', 'RUNNING', 'REPRODUCED', 'NOT_REPRODUCED', 'INCONCLUSIVE', 'FAILED')),
    execution_environment TEXT NOT NULL DEFAULT 'foundry',
    execution_trace TEXT,
    gas_used BIGINT,
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 8. Patch Verifications
CREATE TABLE IF NOT EXISTS public.patch_verifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    test_execution_id UUID NOT NULL REFERENCES public.test_executions(id) ON DELETE CASCADE,
    finding_id UUID NOT NULL REFERENCES public.findings(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    original_contract_id UUID NOT NULL REFERENCES public.contracts(id) ON DELETE CASCADE,
    patched_contract_id UUID REFERENCES public.contracts(id) ON DELETE SET NULL,
    verification_status TEXT NOT NULL DEFAULT 'INCONCLUSIVE' CHECK (verification_status IN ('PATCH_VERIFIED', 'PATCH_FAILED', 'REGRESSION_DETECTED', 'INCONCLUSIVE')),
    exploit_prevented BOOLEAN NOT NULL DEFAULT false,
    legitimate_behavior_preserved BOOLEAN NOT NULL DEFAULT false,
    verification_evidence TEXT,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 9. Reports
CREATE TABLE IF NOT EXISTS public.reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES public.projects(id) ON DELETE CASCADE,
    analysis_id UUID NOT NULL REFERENCES public.analyses(id) ON DELETE CASCADE,
    report_type TEXT NOT NULL DEFAULT 'JSON' CHECK (report_type IN ('JSON', 'MARKDOWN', 'HTML', 'PDF')),
    report_data JSONB,
    storage_path TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

-- 10. Performance Indexes
CREATE INDEX IF NOT EXISTS idx_projects_user_id ON public.projects(user_id);
CREATE INDEX IF NOT EXISTS idx_contracts_project_id ON public.contracts(project_id);
CREATE INDEX IF NOT EXISTS idx_contracts_user_id ON public.contracts(user_id);
CREATE INDEX IF NOT EXISTS idx_analyses_project_id ON public.analyses(project_id);
CREATE INDEX IF NOT EXISTS idx_analyses_contract_id ON public.analyses(contract_id);
CREATE INDEX IF NOT EXISTS idx_analyses_user_id ON public.analyses(user_id);
CREATE INDEX IF NOT EXISTS idx_findings_analysis_id ON public.findings(analysis_id);
CREATE INDEX IF NOT EXISTS idx_findings_user_id ON public.findings(user_id);
CREATE INDEX IF NOT EXISTS idx_findings_severity ON public.findings(severity);
CREATE INDEX IF NOT EXISTS idx_exploit_incidents_category ON public.exploit_incidents(vulnerability_type);
CREATE INDEX IF NOT EXISTS idx_test_executions_finding_id ON public.test_executions(finding_id);
CREATE INDEX IF NOT EXISTS idx_test_executions_user_id ON public.test_executions(user_id);
CREATE INDEX IF NOT EXISTS idx_patch_verifications_execution_id ON public.patch_verifications(test_execution_id);
CREATE INDEX IF NOT EXISTS idx_patch_verifications_user_id ON public.patch_verifications(user_id);
CREATE INDEX IF NOT EXISTS idx_reports_user_id ON public.reports(user_id);

-- 11. Enable Row Level Security (RLS) on all tables
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.contracts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.findings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.exploit_incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.test_executions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.patch_verifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reports ENABLE ROW LEVEL SECURITY;

-- 12. RLS Policies

-- Profiles
CREATE POLICY "Users can view own profile" ON public.profiles
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own profile" ON public.profiles
    FOR UPDATE USING (auth.uid() = id);

-- Projects
CREATE POLICY "Users can view own projects" ON public.projects
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can create own projects" ON public.projects
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own projects" ON public.projects
    FOR UPDATE USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own projects" ON public.projects
    FOR DELETE USING (auth.uid() = user_id);

-- Contracts
CREATE POLICY "Users can view own contracts" ON public.contracts
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own contracts" ON public.contracts
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can delete own contracts" ON public.contracts
    FOR DELETE USING (auth.uid() = user_id);

-- Analyses
CREATE POLICY "Users can view own analyses" ON public.analyses
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can create own analyses" ON public.analyses
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own analyses" ON public.analyses
    FOR UPDATE USING (auth.uid() = user_id);

-- Findings
CREATE POLICY "Users can view own findings" ON public.findings
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own findings" ON public.findings
    FOR INSERT WITH CHECK (auth.uid() = user_id);

-- Exploit Incidents: Readable by all authenticated or anonymous clients
CREATE POLICY "Exploit incidents are readable by all" ON public.exploit_incidents
    FOR SELECT USING (true);

-- Test Executions
CREATE POLICY "Users can view own test executions" ON public.test_executions
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own test executions" ON public.test_executions
    FOR INSERT WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own test executions" ON public.test_executions
    FOR UPDATE USING (auth.uid() = user_id);

-- Patch Verifications
CREATE POLICY "Users can view own patch verifications" ON public.patch_verifications
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own patch verifications" ON public.patch_verifications
    FOR INSERT WITH CHECK (auth.uid() = user_id);

-- Reports
CREATE POLICY "Users can view own reports" ON public.reports
    FOR SELECT USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own reports" ON public.reports
    FOR INSERT WITH CHECK (auth.uid() = user_id);

-- 13. Auto-provision profile on auth.users insert
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO public.profiles (id, email, full_name, avatar_url, role)
    VALUES (
        new.id,
        new.email,
        coalesce(new.raw_user_meta_data->>'full_name', split_part(new.email, '@', 1)),
        new.raw_user_meta_data->>'avatar_url',
        'auditor'
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_user();
