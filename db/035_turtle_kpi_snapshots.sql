CREATE OR REPLACE FUNCTION save_ims_process(actor bigint,target bigint,parent bigint,identifier text,payload jsonb,publish boolean,enabled boolean,why text) RETURNS bigint
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,public AS $$
DECLARE node public.ims_processes; parent_node public.ims_processes; previous jsonb; definitions jsonb;
BEGIN
 IF NOT public.is_qmb(actor) THEN RAISE EXCEPTION 'QMB required'; END IF;
 PERFORM pg_advisory_xact_lock(hashtext('ims-process-tree'));
 IF jsonb_typeof(payload)<>'object' OR coalesce(length(btrim(payload->>'title')),0)=0 OR length(payload->>'title')>300 THEN RAISE EXCEPTION 'Title required'; END IF;
 IF NOT EXISTS(SELECT 1 FROM public.users u JOIN public.auth_user a ON a.id=u.auth_user_id WHERE u.id=(payload->>'owner_id')::bigint AND u.active AND a.is_active) THEN RAISE EXCEPTION 'Active process owner required'; END IF;
 IF target IS NULL THEN
  IF parent IS NOT NULL THEN
   SELECT * INTO STRICT parent_node FROM public.ims_processes WHERE id=parent;
   IF parent_node.level>=16 OR NOT parent_node.active THEN RAISE EXCEPTION 'Invalid parent'; END IF;
  END IF;
  INSERT INTO public.ims_processes(parent_id,level,code,draft)
  VALUES(parent,coalesce(parent_node.level,0)+1,btrim(identifier),payload) RETURNING * INTO node;
 ELSE
  SELECT * INTO STRICT node FROM public.ims_processes WHERE id=target FOR UPDATE;
  previous:=node.draft;
 END IF;
 IF publish AND (NOT enabled OR coalesce(length(btrim(payload->>'description')),0)=0) THEN RAISE EXCEPTION 'Description and active process required for publication'; END IF;
 IF publish AND node.parent_id IS NOT NULL AND EXISTS(
  WITH RECURSIVE ancestors AS (SELECT * FROM public.ims_processes WHERE id=node.parent_id UNION ALL SELECT p.* FROM public.ims_processes p JOIN ancestors a ON p.id=a.parent_id)
  SELECT 1 FROM ancestors WHERE live IS NULL OR NOT active) THEN RAISE EXCEPTION 'Publish ancestors first'; END IF;
 -- Serialize definition changes with this process publication. Values stay separate.
 PERFORM 1 FROM public.process_controls WHERE process_id=node.id AND kind='kpi' ORDER BY id FOR SHARE;
 IF publish THEN
  definitions:=coalesce((
   SELECT jsonb_agg(jsonb_build_object('id',c.id,'revision',c.revision,'data',c.payload) ORDER BY lower(c.payload->>'title'),c.id)
   FROM public.process_controls c WHERE c.process_id=node.id AND c.kind='kpi' AND c.active
  ),'[]'::jsonb);
 ELSE
  definitions:=coalesce(node.live->'kpi_definitions','[]'::jsonb);
 END IF;
 payload:=payload-'kpi_definitions';
 IF jsonb_array_length(definitions)>0 THEN
  payload:=jsonb_set(payload,'{kpi_definitions}',definitions);
 END IF;
 UPDATE public.ims_processes SET draft=payload,active=enabled,updated_at=clock_timestamp(),
  live=CASE WHEN publish THEN payload ELSE live END,revision=revision+CASE WHEN publish THEN 1 ELSE 0 END WHERE id=node.id RETURNING * INTO node;
 IF publish THEN INSERT INTO public.standard_reference_usage(reference_id) SELECT value::bigint FROM jsonb_array_elements_text(coalesce(payload->'references','[]'::jsonb)) ON CONFLICT DO NOTHING; END IF;
 IF publish THEN INSERT INTO public.ims_process_revisions(process_id,revision,payload,actor_id) VALUES(node.id,node.revision,payload,actor); END IF;
 INSERT INTO public.audit_events(actor_id,action,object_type,object_id,reason,details)
 VALUES(actor,CASE WHEN publish THEN 'PUBLISH_PROCESS' ELSE 'SAVE_PROCESS' END,'process',node.id::text,coalesce(nullif(btrim(why),''),'Keine zusätzliche Begründung angegeben.'),jsonb_build_object('before',previous,'after',payload,'revision',node.revision,'active',enabled));
 RETURN node.id;
END;
$$;
