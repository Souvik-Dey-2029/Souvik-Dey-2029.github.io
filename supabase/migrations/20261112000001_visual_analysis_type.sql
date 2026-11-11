-- Permit the analysis type emitted by the Visual Security Explorer endpoint.
-- Without this migration, PostgreSQL rejects its INSERT with a CHECK violation,
-- causing POST /visual-analysis/projects/:id/analyze to return HTTP 500.
ALTER TABLE public.analyses
    DROP CONSTRAINT IF EXISTS analyses_analysis_type_check;

ALTER TABLE public.analyses
    ADD CONSTRAINT analyses_analysis_type_check
    CHECK (analysis_type IN ('quick', 'deep', 'historical_exploit_replay', 'visual_security_explorer'));
