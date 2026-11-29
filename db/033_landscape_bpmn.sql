-- A NULL process identifies the single editable company process landscape.
ALTER TABLE process_bpmn DROP CONSTRAINT process_bpmn_pkey;
ALTER TABLE process_bpmn ALTER COLUMN process_id DROP NOT NULL;
ALTER TABLE process_bpmn ADD COLUMN diagram_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY;
ALTER TABLE process_bpmn ADD CONSTRAINT process_bpmn_target_unique UNIQUE NULLS NOT DISTINCT (process_id);
ALTER TABLE process_bpmn_revisions ALTER COLUMN process_id DROP NOT NULL;
ALTER TABLE process_bpmn_revisions DROP CONSTRAINT process_bpmn_revisions_process_id_revision_key;
ALTER TABLE process_bpmn_revisions ADD CONSTRAINT process_bpmn_revision_target_unique UNIQUE NULLS NOT DISTINCT (process_id,revision);
CREATE OR REPLACE FUNCTION save_process_bpmn(actor bigint,target bigint,content text,expected integer,publish boolean,why text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
DECLARE item public.process_bpmn; marker text; document_id bigint; release_id bigint; document_ids bigint[]:=ARRAY[]::bigint[];
BEGIN
 IF NOT public.is_qmb(actor) THEN RAISE EXCEPTION 'QMB required'; END IF;
 IF content IS NULL OR octet_length(content)>2097152 THEN RAISE EXCEPTION 'BPMN content required'; END IF;
 IF target IS NOT NULL THEN
  PERFORM 1 FROM public.ims_processes WHERE id=target AND active FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Active process required'; END IF;
  IF publish AND EXISTS(WITH RECURSIVE ancestors AS (SELECT * FROM public.ims_processes WHERE id=target UNION ALL SELECT p.* FROM public.ims_processes p JOIN ancestors a ON p.id=a.parent_id) SELECT 1 FROM ancestors WHERE NOT active OR live IS NULL) THEN RAISE EXCEPTION 'Publish processes first'; END IF;
 END IF;
 IF publish THEN
  IF content ~* '<![[:space:]]*(DOCTYPE|ENTITY)' THEN RAISE EXCEPTION 'Unsafe XML'; END IF;
  FOR marker IN SELECT x::text FROM unnest(xpath('//bpmn:documentation/text()',xmlparse(document content),ARRAY[ARRAY['bpmn','http://www.omg.org/spec/BPMN/20100524/MODEL']])) x LOOP
   IF marker LIKE 'IMS-DOCUMENT-ID:%' THEN
    IF marker !~ '^IMS-DOCUMENT-ID:[0-9]{1,19}$' THEN RAISE EXCEPTION 'BPMN_DOCUMENTS_NOT_RELEASED'; END IF;
    IF substring(marker FROM 17)::numeric<1 OR substring(marker FROM 17)::numeric>9223372036854775807 THEN RAISE EXCEPTION 'BPMN_DOCUMENTS_NOT_RELEASED'; END IF;
    document_ids:=array_append(document_ids,substring(marker FROM 17)::bigint);
   END IF;
  END LOOP;
  -- Match the document workflow: version first, then document and lifecycle lock.
  FOR document_id IN SELECT DISTINCT x FROM unnest(document_ids) x ORDER BY x LOOP
   release_id:=public.current_release(document_id);
   IF release_id IS NULL THEN RAISE EXCEPTION 'BPMN_DOCUMENTS_NOT_RELEASED'; END IF;
   PERFORM 1 FROM public.document_versions WHERE id=release_id AND status='APPROVED' FOR SHARE;
   IF NOT FOUND THEN RAISE EXCEPTION 'BPMN_DOCUMENTS_NOT_RELEASED'; END IF;
   PERFORM 1 FROM public.documents WHERE id=document_id FOR SHARE;
   PERFORM pg_advisory_xact_lock_shared(document_id);
   IF public.current_release(document_id) IS DISTINCT FROM release_id OR NOT EXISTS(
    SELECT 1 FROM public.documents d WHERE d.id=document_id AND d.active AND (NOT d.login_required OR public.can_read_version(actor,release_id))
   ) THEN RAISE EXCEPTION 'BPMN_DOCUMENTS_NOT_RELEASED'; END IF;
  END LOOP;
 END IF;
 INSERT INTO public.process_bpmn(process_id,draft_xml) VALUES(target,content) ON CONFLICT DO NOTHING;
 SELECT * INTO STRICT item FROM public.process_bpmn WHERE process_id IS NOT DISTINCT FROM target FOR UPDATE;
 IF item.edit_version IS DISTINCT FROM expected THEN RAISE EXCEPTION 'Concurrent diagram update'; END IF;
 UPDATE public.process_bpmn SET draft_xml=content,live_xml=CASE WHEN publish THEN content ELSE live_xml END,edit_version=edit_version+1,revision=revision+CASE WHEN publish THEN 1 ELSE 0 END,updated_at=clock_timestamp() WHERE process_id IS NOT DISTINCT FROM target RETURNING * INTO item;
 IF publish THEN INSERT INTO public.process_bpmn_revisions(process_id,revision,xml,actor_id) VALUES(target,item.revision,content,actor); END IF;
 INSERT INTO public.audit_events(actor_id,action,object_type,object_id,reason,details) VALUES(actor,CASE WHEN publish THEN 'PUBLISH_BPMN' ELSE 'SAVE_BPMN' END,'process_bpmn',coalesce(target::text,'landscape'),coalesce(nullif(btrim(why),''),'Keine zusätzliche Begründung angegeben.'),jsonb_build_object('edit_version',item.edit_version,'revision',item.revision,'bytes',octet_length(content)));
 RETURN item.edit_version;
END;
$$;
