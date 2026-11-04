-- Migration: 20261104000003_storage_buckets.sql
-- Description: Create private storage buckets for contracts and reports with RLS

-- 1. Insert storage buckets if they do not exist
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES 
    ('contracts', 'contracts', false, 10485760, ARRAY['text/plain', 'application/octet-stream', 'text/x-solidity', 'text/markdown', 'application/json']),
    ('reports', 'reports', false, 10485760, ARRAY['application/json', 'text/markdown', 'text/html', 'application/pdf'])
ON CONFLICT (id) DO UPDATE SET
    public = false,
    file_size_limit = 10485760;

-- 2. Storage policies for contracts bucket (storage.objects already has RLS enabled by Supabase)
-- Objects are organized as contracts/{user_id}/{project_id}/{contract_id}.sol
DROP POLICY IF EXISTS "Users can upload own contracts" ON storage.objects;
CREATE POLICY "Users can upload own contracts" ON storage.objects
    FOR INSERT WITH CHECK (
        bucket_id = 'contracts' AND
        auth.uid()::text = (storage.foldername(name))[1]
    );

DROP POLICY IF EXISTS "Users can view own contracts" ON storage.objects;
CREATE POLICY "Users can view own contracts" ON storage.objects
    FOR SELECT USING (
        bucket_id = 'contracts' AND
        auth.uid()::text = (storage.foldername(name))[1]
    );

DROP POLICY IF EXISTS "Users can update own contracts" ON storage.objects;
CREATE POLICY "Users can update own contracts" ON storage.objects
    FOR UPDATE USING (
        bucket_id = 'contracts' AND
        auth.uid()::text = (storage.foldername(name))[1]
    );

DROP POLICY IF EXISTS "Users can delete own contracts" ON storage.objects;
CREATE POLICY "Users can delete own contracts" ON storage.objects
    FOR DELETE USING (
        bucket_id = 'contracts' AND
        auth.uid()::text = (storage.foldername(name))[1]
    );

-- 3. Storage policies for reports bucket
-- Objects are organized as reports/{user_id}/{report_id}.json
DROP POLICY IF EXISTS "Users can upload own reports" ON storage.objects;
CREATE POLICY "Users can upload own reports" ON storage.objects
    FOR INSERT WITH CHECK (
        bucket_id = 'reports' AND
        auth.uid()::text = (storage.foldername(name))[1]
    );

DROP POLICY IF EXISTS "Users can view own reports" ON storage.objects;
CREATE POLICY "Users can view own reports" ON storage.objects
    FOR SELECT USING (
        bucket_id = 'reports' AND
        auth.uid()::text = (storage.foldername(name))[1]
    );

DROP POLICY IF EXISTS "Users can delete own reports" ON storage.objects;
CREATE POLICY "Users can delete own reports" ON storage.objects
    FOR DELETE USING (
        bucket_id = 'reports' AND
        auth.uid()::text = (storage.foldername(name))[1]
    );
