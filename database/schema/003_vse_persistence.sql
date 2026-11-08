-- ExploitReplay: Database Schema Additions for Visual Security Explorer
-- File: 003_vse_persistence.sql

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

