-- REVIEW DRAFT ONLY. Not an automatic Supabase migration.
-- Run against a disposable staging copy before applying to production.
BEGIN;
-- Historical wishes must never be removed as a side effect of a public insert.
-- Existing rows are left untouched. Keep the function for later owner review.
ALTER TABLE public.wishes DISABLE TRIGGER prune_previous_occasion_wishes;

-- Guests may supply the fields used by the existing v2.0 client,
-- but may not override server-controlled primary keys, timestamps or likes.
REVOKE INSERT ON public.wishes FROM anon;
GRANT INSERT (client_id,sender,recipient,message,symbol,room_id,occasion_id,occasion_year)
 ON public.wishes TO anon;
REVOKE INSERT ON public.wish_reports FROM anon;
GRANT INSERT (wish_client_id,reason) ON public.wish_reports TO anon;

-- The existing public SELECT RLS policy permits an invoker to inspect
-- public wishes; no privileged function or access to private reports is added.
CREATE INDEX IF NOT EXISTS wishes_room_recent_idx
 ON public.wishes (room_id,created_at DESC);
CREATE OR REPLACE FUNCTION private.guard_guest_wish_insert()
RETURNS trigger LANGUAGE plpgsql SECURITY INVOKER SET search_path = ''
AS $guard$
DECLARE normalized_message text;
BEGIN
 IF current_user <> 'anon' THEN RETURN NEW; END IF;
 IF NEW.room_id NOT IN ('cong-dong','lop-hoc','gia-dinh','ban-be') THEN
   RAISE EXCEPTION USING ERRCODE='23514', MESSAGE='Invalid public room';
 END IF;
 IF NEW.client_id IS NULL OR pg_catalog.char_length(NEW.client_id) NOT BETWEEN 1 AND 100 THEN
   RAISE EXCEPTION USING ERRCODE='23514', MESSAGE='Invalid wish identifier';
 END IF;
 normalized_message := pg_catalog.lower(pg_catalog.btrim(NEW.message));
 -- Serialize identical content within a room, including concurrent requests.
 PERFORM pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(
   NEW.room_id || ':' || normalized_message, 0));
 IF EXISTS (
   SELECT 1 FROM public.wishes w
   WHERE w.room_id=NEW.room_id
     AND w.created_at >= pg_catalog.now() - interval '30 seconds'
     AND pg_catalog.lower(pg_catalog.btrim(w.message))=normalized_message
     AND w.client_id IS DISTINCT FROM NEW.client_id
 ) THEN
   RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='Please wait before repeating this wish';
 END IF;
 RETURN NEW;
END;
$guard$;
REVOKE ALL ON FUNCTION private.guard_guest_wish_insert() FROM PUBLIC;
DROP TRIGGER IF EXISTS guard_guest_wish_insert ON public.wishes;
CREATE TRIGGER guard_guest_wish_insert BEFORE INSERT ON public.wishes
 FOR EACH ROW EXECUTE FUNCTION private.guard_guest_wish_insert();
COMMIT;
-- Remaining work: real per-account quotas with authenticated guest sessions
-- and CAPTCHA; unique per-account likes; abuse-resistant reports.
-- This draft only suppresses short-window identical public wish content.
