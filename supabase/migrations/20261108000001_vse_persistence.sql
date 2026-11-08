-- ExploitReplay: Visual Security Explorer Persistence Schema Migration
-- Migration: 20261108000001_vse_persistence.sql
-- Description: Adds durable tables for Visual Security Explorer artifacts, graph topology, attack paths, and finding review statuses.

-- 1. Create visual_analysis_artifacts table
CREATE TABLE IF NOT EXISTS visual_analysis_artifacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    analysis_id UUID NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    user_id UUID NOT NULL,
    graph_data JSONB,
    attack_paths JSONB,
    dependency_info JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS idx_vse_artifacts_project_id ON visual_analysis_artifacts(project_id);
CREATE INDEX IF NOT EXISTS idx_vse_artifacts_analysis_id ON visual_analysis_artifacts(analysis_id);
CREATE INDEX IF NOT EXISTS idx_vse_artifacts_user_id ON visual_analysis_artifacts(user_id);

-- Enable RLS for visual_analysis_artifacts
ALTER TABLE visual_analysis_artifacts ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view their own VSE artifacts"
    ON visual_analysis_artifacts FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert their own VSE artifacts"
    ON visual_analysis_artifacts FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update their own VSE artifacts"
    ON visual_analysis_artifacts FOR UPDATE
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can delete their own VSE artifacts"
    ON visual_analysis_artifacts FOR DELETE
    USING (auth.uid() = user_id);

-- 2. Create finding_review_statuses table
CREATE TABLE IF NOT EXISTS finding_review_statuses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    finding_id UUID NOT NULL REFERENCES findings(id) ON DELETE CASCADE,
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL,
    status TEXT NOT NULL DEFAULT 'OPEN',
    notes TEXT,
    updated_by UUID NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc'::text, now())
);

CREATE INDEX IF NOT EXISTS idx_finding_reviews_finding_id ON finding_review_statuses(finding_id);
CREATE INDEX IF NOT EXISTS idx_finding_reviews_project_id ON finding_review_statuses(project_id);
CREATE INDEX IF NOT EXISTS idx_finding_reviews_user_id ON finding_review_statuses(user_id);

-- Enable RLS for finding_review_statuses
ALTER TABLE finding_review_statuses ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view review statuses for their own findings"
    ON finding_review_statuses FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert review statuses for their findings"
    ON finding_review_statuses FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update review statuses for their findings"
    ON finding_review_statuses FOR UPDATE
    USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can delete review statuses for their findings"
    ON finding_review_statuses FOR DELETE
    USING (auth.uid() = user_id);

