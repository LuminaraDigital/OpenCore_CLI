"""Lead pipeline and ICP research."""



from __future__ import annotations



import json

import logging

import threading

from typing import Any, Dict, List, Optional



from sqlalchemy.orm import Session



from app.db import repositories as repo

from app.db.models import ApprovalType

from app.services.approval_service import ApprovalService

from services.lead_gen.conversation_scorer import ConversationScorer

from services.lead_gen.email_personaliser import ColdEmailPersonaliser

from services.lead_gen.follow_up_sequencer import FollowUpSequencer

from services.lead_gen.icp_researcher import ICPResearcher

from services.lead_gen.job_store import create_research_job, get_job, save_job

from services.lead_gen.models import LeadCandidate, Message

from services.lead_gen.pipeline_manager import PipelineManager



logger = logging.getLogger(__name__)





class LeadsService:

    def __init__(self, db: Session) -> None:

        self.db = db

        self.pipeline = PipelineManager(db)



    def start_batch_research(self, profile_id: str, batch_size: int = 20) -> Dict[str, Any]:

        job = create_research_job(profile_id, batch_size)



        def _run() -> None:

            from app.db.session import session_scope



            job.status = "running"

            save_job(job)

            try:

                researcher = ICPResearcher()

                candidates = researcher.research_matching_businesses(profile_id, batch_size)

                ids: List[str] = []

                with session_scope() as db:

                    pipeline = PipelineManager(db)

                    for i, cand in enumerate(candidates):

                        row = repo.create_lead(

                            db,

                            profile_id=profile_id,

                            business_name=cand.business_name,

                            website=cand.website,

                            fit_score=cand.fit_score,

                            research_notes=json.dumps(

                                {

                                    "fit_reasoning": cand.fit_reasoning,

                                    "triggers": cand.trigger_events,

                                    "factors": cand.icp_match_factors,

                                    "phone": cand.phone,

                                    "location": cand.location,

                                    "industry": cand.industry,

                                }

                            ),

                        )

                        pipeline.move_to_stage(row.id, "RESEARCHED")

                        ids.append(row.id)

                        job.progress = i + 1

                        job.leads_created = len(ids)

                        job.result_ids = ids

                        save_job(job)

                job.status = "completed"

                save_job(job)

            except Exception as exc:

                logger.exception("Batch research failed")

                job.status = "failed"

                job.error = str(exc)

                save_job(job)



        threading.Thread(target=_run, daemon=True).start()

        return {"job_id": job.job_id, "status": job.status, "profile_id": profile_id}



    def research_status(self, job_id: str) -> Dict[str, Any]:

        job = get_job(job_id)

        if not job:

            raise ValueError(f"Job not found: {job_id}")

        return {

            "job_id": job.job_id,

            "status": job.status,

            "progress": job.progress,

            "total": job.total,

            "leads_created": job.leads_created,

            "result_ids": job.result_ids,

            "error": job.error,

        }



    def run_icp_research(self, profile_id: str) -> Dict[str, Any]:

        """Synchronous research (legacy endpoint)."""

        researcher = ICPResearcher()

        candidates = researcher.research_matching_businesses(profile_id, 20)

        created = []

        for cand in candidates:

            row = repo.create_lead(

                self.db,

                profile_id=profile_id,

                business_name=cand.business_name,

                website=cand.website,

                fit_score=cand.fit_score,

                research_notes=json.dumps(

                    {

                        "fit_reasoning": cand.fit_reasoning,

                        "triggers": cand.trigger_events,

                        "location": cand.location,

                        "industry": cand.industry,

                    }

                ),

            )

            self.pipeline.move_to_stage(row.id, "RESEARCHED")

            created.append(row)

        return {

            "profile_id": profile_id,

            "leads_created": len(created),

            "leads": [row.id for row in created],

        }

    def intake_business(
        self,
        profile_id: str,
        *,
        website: str = "",
        business_name: str = "",
        location: str = "",
        industry: str = "",
        auto_draft: bool = True,
    ) -> Dict[str, Any]:
        """Add a user-found business: crawl site, enrich, score, optional OBLITERATUS draft."""
        from services import business_dna_service as dna_svc
        from services.lead_gen.intake import (
            build_intake_candidate,
            extract_url,
            score_intake_fit,
        )

        url = extract_url(website) or (website.strip() if website.startswith("http") else "")
        if not url and not business_name:
            raise ValueError("Provide a website URL or business name")

        profile = dna_svc.load_profile(profile_id)
        candidate, meta = build_intake_candidate(
            website=url or f"https://{business_name.replace(' ', '').lower()}.com",
            business_name=business_name,
            location=location,
            industry=industry,
        )
        from services.lead_gen.brain_client import LuminaraBrainClient

        candidate = score_intake_fit(
            candidate, profile, meta.get("research") or {}, LuminaraBrainClient()
        )

        row = repo.create_lead(
            self.db,
            profile_id=profile_id,
            business_name=candidate.business_name,
            website=candidate.website,
            fit_score=candidate.fit_score,
            research_notes=json.dumps(meta),
        )
        self.pipeline.move_to_stage(row.id, "RESEARCHED")

        result: Dict[str, Any] = {
            "lead_id": row.id,
            "business_name": candidate.business_name,
            "website": candidate.website,
            "fit_score": candidate.fit_score,
            "fit_reasoning": candidate.fit_reasoning,
            "research": meta.get("research"),
            "draft": None,
            "approval_id": None,
        }

        if auto_draft:
            draft_res = self.personalise_email(row.id)
            result["draft"] = draft_res.get("draft")
            result["approval_id"] = draft_res.get("approval_id")
            result["markdown"] = draft_res.get("markdown")

        return result

    def draft_variants_for_lead(
        self, lead_id: str, variants: int = 3
    ) -> Dict[str, Any]:
        return self.personalise_email_variants(lead_id, variants=variants)

    def _candidate_from_lead(self, lead) -> LeadCandidate:

        notes: Dict[str, Any] = {}

        if lead.research_notes:

            try:

                notes = json.loads(lead.research_notes)

            except json.JSONDecodeError:

                notes = {"fit_reasoning": lead.research_notes}

        return LeadCandidate(

            business_name=lead.business_name,

            website=lead.website or "",

            location=notes.get("location", ""),

            industry=notes.get("industry", ""),

            fit_score=float(lead.fit_score or 5),

            fit_reasoning=notes.get("fit_reasoning", ""),

            trigger_events=notes.get("triggers", []),

            lead_id=lead.id,

        )



    def personalise_email(
        self,
        lead_id: str,
        context: Optional[str] = None,
        *,
        outreach_goal: Optional[str] = None,
        outreach_role_id: Optional[str] = None,
        example_messages: Optional[List[str]] = None,
        email_template_id: Optional[str] = None,
    ) -> Dict[str, Any]:

        from services import business_dna_service as dna_svc
        from services.lead_gen.lead_metadata import (
            dump_lead_meta,
            parse_lead_meta,
            set_outreach_context,
        )

        lead = repo.get_lead(self.db, lead_id)

        if not lead:

            raise ValueError(f"Lead not found: {lead_id}")

        profile = dna_svc.load_profile(lead.profile_id)

        candidate = self._candidate_from_lead(lead)

        meta = parse_lead_meta(lead.research_notes)

        set_outreach_context(
            meta,
            goal=outreach_goal,
            role_id=outreach_role_id,
            example_messages=example_messages,
        )

        octx = meta.get("outreach") or {}

        draft = ColdEmailPersonaliser().draft_outreach(
            candidate,
            profile,
            outreach_goal=outreach_goal or octx.get("goal"),
            outreach_role_id=outreach_role_id or octx.get("role_id"),
            example_messages=example_messages or octx.get("example_messages"),
            extra_context=context,
        )

        markdown = draft.to_markdown()

        if context and context not in markdown:

            markdown = f"{markdown}\n\n<!-- context: {context} -->"

        template_id = str(
            email_template_id or meta.get("email_template_id") or "outreach_3d"
        )
        html_pack = self._render_draft_html(
            draft,
            lead.business_name,
            template_id=template_id,
        )
        meta["email_template_id"] = template_id
        meta["draft_struct"] = html_pack["draft_struct"]
        meta["draft_subject"] = html_pack.get("subject") or (
            draft.subject_variants[0] if draft.subject_variants else f"Idea for {lead.business_name}"
        )

        repo.update_lead(
            self.db,
            lead_id,
            email_draft=markdown,
            research_notes=dump_lead_meta(meta),
        )

        self.pipeline.move_to_stage(lead_id, "DRAFTED")



        approval = ApprovalService(self.db).create_approval(

            ApprovalType.SEND_EMAIL.value,

            title=f"Send outreach to {lead.business_name}",

            description="Personalised first-touch email (HTML template)",

            payload={
                "lead_id": lead_id,
                "draft": markdown,
                "body": markdown,
                "subject": meta["draft_subject"],
                "to": meta.get("email") or "",
                "email_template_id": template_id,
                "draft_struct": html_pack["draft_struct"],
            },

            profile_id=lead.profile_id,

        )

        return {

            "lead_id": lead_id,

            "draft": {

                "subject_variants": draft.subject_variants,

                "hook_observation": draft.hook_observation,

                "body_markdown": draft.body_markdown,

                "ps_line": draft.ps_line,

                "research": draft.research.to_dict() if draft.research else None,

            },

            "markdown": markdown,

            "approval_id": approval.id,

            "prompt_used": draft.prompt_used,

            "email_template_id": template_id,

            "email_html_preview": html_pack.get("html"),

            "email_templates": html_pack.get("templates"),

        }

    def _render_draft_html(
        self,
        draft: Any,
        business_name: str,
        *,
        template_id: str = "outreach_pro",
    ) -> Dict[str, Any]:
        from services.email.template_renderer import (
            draft_from_email_draft_obj,
            list_templates,
            render_outreach_template,
        )

        struct = draft_from_email_draft_obj(draft, business_name=business_name)
        struct.setdefault("cta_url", "https://luminaradigital.io/contact")
        subject = ""
        subs = struct.get("subject_variants") or []
        if subs:
            subject = str(subs[0])
        html = render_outreach_template(
            struct,
            template_id=template_id,
            preheader=str(struct.get("hook_observation") or ""),
        )
        return {
            "html": html,
            "draft_struct": struct,
            "subject": subject,
            "templates": list_templates(),
        }

    def render_lead_email_html(
        self,
        lead_id: str,
        *,
        template_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        from services.email.template_renderer import list_templates, parse_draft_from_markdown

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        from services.lead_gen.lead_metadata import parse_lead_meta

        meta = parse_lead_meta(lead.research_notes)
        tid = template_id or meta.get("email_template_id") or "outreach_3d"
        struct = meta.get("draft_struct")
        if not struct:
            struct = parse_draft_from_markdown(
                lead.email_draft or "", business_name=lead.business_name
            )
        from services.lead_gen.models import EmailDraft

        fake = EmailDraft(
            subject_variants=struct.get("subject_variants") or [],
            opening_line=struct.get("opening_line") or "",
            problem_connection=struct.get("problem_connection") or "",
            value_proposition=struct.get("value_proposition") or "",
            social_proof=struct.get("social_proof") or "",
            cta=struct.get("cta") or "Book a quick call",
            body_markdown=struct.get("body_markdown") or "",
            hook_observation=struct.get("hook_observation") or "",
            ps_line=struct.get("ps_line"),
        )
        pack = self._render_draft_html(fake, lead.business_name, template_id=tid)
        return {
            "lead_id": lead_id,
            "email_template_id": tid,
            "html": pack["html"],
            "subject": meta.get("draft_subject") or pack.get("subject"),
            "templates": list_templates(),
        }

    def set_lead_email_template(self, lead_id: str, template_id: str) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import dump_lead_meta, parse_lead_meta

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        meta = parse_lead_meta(lead.research_notes)
        meta["email_template_id"] = template_id
        repo.update_lead(self.db, lead_id, research_notes=dump_lead_meta(meta))
        return self.render_lead_email_html(lead_id, template_id=template_id)

    def personalise_email_variants(
        self,
        lead_id: str,
        context: Optional[str] = None,
        *,
        variants: int = 3,
        outreach_goal: Optional[str] = None,
        outreach_role_id: Optional[str] = None,
        example_messages: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        from services import business_dna_service as dna_svc
        from services.lead_gen.lead_metadata import (
            dump_lead_meta,
            parse_lead_meta,
            set_outreach_context,
        )
        from services.lead_gen.variant_drafter import VariantEmailDrafter

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        profile = dna_svc.load_profile(lead.profile_id)
        candidate = self._candidate_from_lead(lead)
        meta = parse_lead_meta(lead.research_notes)
        set_outreach_context(
            meta,
            goal=outreach_goal,
            role_id=outreach_role_id,
            example_messages=example_messages,
        )
        octx = meta.get("outreach") or {}
        variant_list = VariantEmailDrafter().draft_variants(
            candidate,
            profile,
            variants=min(3, max(1, variants)),
            outreach_goal=outreach_goal or octx.get("goal"),
            outreach_role_id=outreach_role_id or octx.get("role_id"),
            example_messages=example_messages or octx.get("example_messages"),
            extra_context=context,
        )
        meta["draft_variants"] = variant_list
        repo.update_lead(self.db, lead_id, research_notes=dump_lead_meta(meta))
        research = None
        if variant_list and candidate:
            try:
                from services.lead_gen.email_personaliser import ColdEmailPersonaliser

                research = ColdEmailPersonaliser()._personalisation_research(
                    candidate
                ).to_dict()
            except Exception:
                research = None
        return {
            "lead_id": lead_id,
            "variants": variant_list,
            "research": research,
            "tavily_configured": bool(
                __import__("os").environ.get("TAVILY_API_KEY")
            ),
        }

    def apply_email_variant(
        self,
        lead_id: str,
        *,
        angle: str,
        markdown: str,
        subject_variants: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import dump_lead_meta, parse_lead_meta

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        meta = parse_lead_meta(lead.research_notes)
        meta["selected_variant_angle"] = angle
        repo.update_lead(
            self.db,
            lead_id,
            email_draft=markdown,
            research_notes=dump_lead_meta(meta),
        )
        self.pipeline.move_to_stage(lead_id, "DRAFTED")
        approval = ApprovalService(self.db).create_approval(
            ApprovalType.SEND_EMAIL.value,
            title=f"Send outreach to {lead.business_name}",
            description=f"Variant: {angle}",
            payload={
                "lead_id": lead_id,
                "draft": markdown,
                "variant_angle": angle,
                "subject_variants": subject_variants or [],
            },
            profile_id=lead.profile_id,
        )
        return {
            "lead_id": lead_id,
            "markdown": markdown,
            "approval_id": approval.id,
            "variant_angle": angle,
        }

    def draft_email(
        self,
        lead_id: str,
        context: Optional[str] = None,
        *,
        outreach_goal: Optional[str] = None,
        outreach_role_id: Optional[str] = None,
        example_messages: Optional[List[str]] = None,
    ) -> Dict[str, Any]:

        return self.personalise_email(
            lead_id,
            context,
            outreach_goal=outreach_goal,
            outreach_role_id=outreach_role_id,
            example_messages=example_messages,
        )



    def score_conversation(

        self, lead_id: str, transcript: Optional[str] = None, thread: Optional[List[Dict]] = None

    ) -> Dict[str, Any]:

        lead = repo.get_lead(self.db, lead_id)

        if not lead:

            raise ValueError(f"Lead not found: {lead_id}")



        messages: List[Message] = []

        if thread:

            for m in thread:

                messages.append(

                    Message(role=m.get("role", "lead"), content=m.get("content", ""))

                )

        elif transcript:

            messages = [

                Message(role="rep", content="Initial outreach sent."),

                Message(role="lead", content=transcript),

            ]



        score = ConversationScorer().score_conversation(

            messages, self._candidate_from_lead(lead)

        )

        score_dict = {

            "probability_score": score.probability_score,

            "trajectory": score.trajectory,

            "positive_signals": score.positive_signals,

            "negative_signals": score.negative_signals,

            "recommended_next_action": score.recommended_next_action,

            "urgency": score.urgency,

            "suggested_response_draft": score.suggested_response_draft,

        }

        log = {"transcript": transcript, "thread": thread, "score": score_dict, "scored": True}

        self.pipeline.save_conversation_score(lead_id, score_dict)

        repo.update_lead(self.db, lead_id, conversation_log=json.dumps(log))

        return {"lead_id": lead_id, **score_dict, "prompt_used": score.prompt_used}



    def generate_sequence(self, lead_id: str) -> Dict[str, Any]:

        from services import business_dna_service as dna_svc

        from services.lead_gen.models import ConversationScore



        lead = repo.get_lead(self.db, lead_id)

        if not lead:

            raise ValueError(f"Lead not found: {lead_id}")

        if not lead.email_draft:

            raise ValueError("Draft email first via /personalise-email")



        profile = dna_svc.load_profile(lead.profile_id)

        candidate = self._candidate_from_lead(lead)

        initial = ColdEmailPersonaliser().draft_outreach(candidate, profile)

        initial.body_markdown = lead.email_draft



        conv_score = None

        if lead.conversation_log:

            try:

                log = json.loads(lead.conversation_log)

                if log.get("score"):

                    s = log["score"]

                    conv_score = ConversationScore(

                        probability_score=s["probability_score"],

                        trajectory=s["trajectory"],

                        positive_signals=s.get("positive_signals", []),

                        negative_signals=s.get("negative_signals", []),

                        recommended_next_action=s.get("recommended_next_action", ""),

                        urgency=s.get("urgency", "warm"),

                    )

            except (json.JSONDecodeError, KeyError, TypeError):

                pass



        meta: Dict[str, Any] = {}
        if lead.research_notes:
            try:
                meta = json.loads(lead.research_notes)
            except json.JSONDecodeError:
                meta = {}
        follow_ups = FollowUpSequencer().generate_sequence(
            candidate,
            initial,
            profile,
            sequence_length=5,
            conversation_score=conv_score,
            lead_meta=meta,
        )

        sequence_payload = [

            {

                "day": 0,

                "subject": initial.subject_variants[0],

                "body": initial.body_markdown,

                "type": "initial",

            }

        ]

        for fu in follow_ups:

            sequence_payload.append(

                {

                    "day": fu.day_offset,

                    "subject": fu.subject,

                    "body": fu.body,

                    "angle": fu.angle,

                    "sequence_index": fu.sequence_index,

                    "prompt_used": fu.prompt_used,

                }

            )

        self.pipeline.save_email_sequence(lead_id, sequence_payload)

        return {

            "lead_id": lead_id,

            "sequence": sequence_payload,

            "paused_for_reply": len(follow_ups) == 0 and conv_score is not None,

        }



    def bulk_approve_emails(

        self, profile_id: str, lead_ids: Optional[List[str]] = None

    ) -> Dict[str, Any]:

        leads = repo.list_leads(self.db, profile_id=profile_id)

        if lead_ids:

            leads = [lead for lead in leads if lead.id in lead_ids]

        previews = []

        approved = 0

        for lead in leads:

            if not lead.email_draft:

                continue

            previews.append(

                {

                    "lead_id": lead.id,

                    "business_name": lead.business_name,

                    "preview": lead.email_draft[:500],

                }

            )

            self.pipeline.move_to_stage(lead.id, "APPROVED", notes="Bulk approved")

            approved += 1

        return {"approved": approved, "previews": previews}

    def record_engagement(
        self,
        lead_id: str,
        step_index: int,
        event_type: str,
        *,
        reply_snippet: Optional[str] = None,
    ) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import (
            dump_lead_meta,
            parse_lead_meta,
            record_engagement,
        )
        from services.lead_gen.sequence_engine import record_ab_metric, should_queue_lead

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        meta = parse_lead_meta(lead.research_notes)
        if reply_snippet:
            meta["last_reply_snippet"] = reply_snippet[:2000]
        record_engagement(meta, step_index=step_index, event_type=event_type)  # type: ignore[arg-type]
        if event_type == "reply" and meta.get("stop_on_domain_reply"):
            from services.lead_gen.reply_stop import cancel_followups_on_domain_reply

            peers = repo.list_leads(self.db, profile_id=lead.profile_id)
            peer_meta = [parse_lead_meta(p.research_notes) for p in peers]
            cancel_followups_on_domain_reply(
                peer_meta,
                reply_email=str(meta.get("email") or ""),
            )
            for p, pm in zip(peers, peer_meta):
                if pm.get("sequence_stopped_reason") == "domain_reply":
                    repo.update_lead(self.db, p.id, research_notes=dump_lead_meta(pm))
        ab = meta.get("ab_test") or {}
        if ab.get("test_id") and ab.get("variant") and event_type in ("sent", "opened", "replied"):
            record_ab_metric(ab["test_id"], ab["variant"], event_type)  # type: ignore[arg-type]
        repo.update_lead(self.db, lead_id, research_notes=dump_lead_meta(meta))
        result: Dict[str, Any] = {
            "lead_id": lead_id,
            "event": event_type,
            "step_index": step_index,
            "queueable": should_queue_lead(meta),
            "warm_branch": meta.get("engagement", {}).get("warm_branch", False),
            "suppressed": not should_queue_lead(meta),
        }
        if event_type == "reply":
            self.pipeline.move_to_stage(lead_id, "REPLIED")
            reply_body = str(meta.get("last_reply_snippet") or "").strip()
            if not reply_body:
                reply_body = "Thanks for getting back to me — interested to learn more."
            try:
                score = self.score_conversation(
                    lead_id,
                    thread=[
                        {"role": "rep", "content": lead.email_draft or "Outreach sent."},
                        {"role": "lead", "content": reply_body},
                    ],
                )
                result["conversation_score"] = score
            except Exception as exc:
                logger.warning("Reply auto-score failed for %s: %s", lead_id, exc)
        return result

    def suppress_lead(self, lead_id: str, reason: str = "manual") -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import apply_suppression, dump_lead_meta, parse_lead_meta

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        meta = parse_lead_meta(lead.research_notes)
        apply_suppression(meta, reason)  # type: ignore[arg-type]
        repo.update_lead(self.db, lead_id, research_notes=dump_lead_meta(meta))
        self.pipeline.move_to_stage(lead_id, "LOST", notes=f"Suppressed: {reason}")
        return {"lead_id": lead_id, "suppressed": True, "reason": reason}

    def list_sequence_templates(self) -> List[Dict[str, Any]]:
        from services.lead_gen.industry_templates import list_templates

        return list_templates()

    def apply_sequence_template(
        self, lead_id: str, template_id: str
    ) -> Dict[str, Any]:
        from services import business_dna_service as dna_svc
        from services.lead_gen.lead_metadata import dump_lead_meta, parse_lead_meta, set_campaign
        from services.lead_gen.sequence_engine import build_template_sequence_payload

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        notes = parse_lead_meta(lead.research_notes)
        industry = notes.get("industry", "")
        location = notes.get("location", "")
        payload = build_template_sequence_payload(
            template_id,
            business_name=lead.business_name,
            industry=industry,
            location=location,
            meta=notes,
        )
        try:
            from services.lead_gen.yaml_sequences import yaml_meta_overrides

            notes.update(yaml_meta_overrides(template_id))
        except (ValueError, Exception):
            pass
        set_campaign(notes, payload["campaign_id"], industry=industry)
        notes["email_sequence"] = payload["sequence"]
        notes["sequence_template_id"] = template_id
        from services.lead_gen.eager_schedule import build_eager_schedule
        from services.lead_gen.sequence_scheduler import schedule_sequence_followups

        campaign_cfg = {
            "send_days": notes.get("send_days"),
            "send_window_start": notes.get("send_window_start"),
            "send_window_end": notes.get("send_window_end"),
        }
        notes["eager_schedule"] = build_eager_schedule(
            payload["sequence"], meta=notes, campaign=campaign_cfg
        )
        schedule_sequence_followups(notes, payload["sequence"], from_status="sent")
        subjects = payload.get("initial_subjects") or []
        draft_md = (
            "## Subject variants\n"
            + "\n".join(f"{i}. {s}" for i, s in enumerate(subjects, 1))
            + "\n\n"
            + (payload["sequence"][0].get("body") or "_Load template body via generate-sequence._")
        )
        repo.update_lead(
            self.db,
            lead_id,
            research_notes=dump_lead_meta(notes),
            email_draft=draft_md,
        )
        self.pipeline.move_to_stage(lead_id, "DRAFTED")
        return {"lead_id": lead_id, **payload}

    def assign_campaigns_by_industry(self, profile_id: str) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import dump_lead_meta, parse_lead_meta, set_campaign
        from services.lead_gen.industry_templates import match_template_for_industry
        from services.lead_gen.sequence_engine import assign_industry_campaign

        leads = repo.list_leads(self.db, profile_id=profile_id)
        assigned = 0
        by_campaign: Dict[str, int] = {}
        for lead in leads:
            meta = parse_lead_meta(lead.research_notes)
            industry = meta.get("industry", "")
            tid = match_template_for_industry(industry)
            cid = assign_industry_campaign(industry)
            set_campaign(meta, cid, industry=industry)
            meta["sequence_template_id"] = tid
            repo.update_lead(self.db, lead.id, research_notes=dump_lead_meta(meta))
            assigned += 1
            by_campaign[cid] = by_campaign.get(cid, 0) + 1
        return {"assigned": assigned, "by_campaign": by_campaign}

    def launch_ab_test(
        self,
        profile_id: str,
        lead_ids: List[str],
        *,
        variant_a: str = "trades",
        variant_b: str = "legal",
        name: str = "Sequence A/B",
    ) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import dump_lead_meta, parse_lead_meta, set_ab_assignment
        from services.lead_gen.sequence_engine import assign_lead_to_ab_variant, create_ab_test

        cfg = create_ab_test(
            profile_id,
            lead_ids,
            variant_a_template=variant_a,
            variant_b_template=variant_b,
            name=name,
        )
        for i, lid in enumerate(lead_ids):
            lead = repo.get_lead(self.db, lid)
            if not lead:
                continue
            variant = assign_lead_to_ab_variant(i)
            tmpl = variant_a if variant == "A" else variant_b
            self.apply_sequence_template(lid, tmpl)
            row = repo.get_lead(self.db, lid)
            if row:
                meta = parse_lead_meta(row.research_notes)
                set_ab_assignment(meta, cfg.test_id, variant)
                repo.update_lead(self.db, lid, research_notes=dump_lead_meta(meta))
        return {
            "test_id": cfg.test_id,
            "profile_id": profile_id,
            "lead_count": len(lead_ids),
            "variant_a": variant_a,
            "variant_b": variant_b,
        }

    def evaluate_ab_test(self, test_id: str) -> Dict[str, Any]:
        from services.lead_gen.sequence_engine import evaluate_ab_winner

        return evaluate_ab_winner(test_id)

    def resolve_sequence_for_lead(self, lead_id: str) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import parse_lead_meta
        from services.lead_gen.sequence_engine import apply_engagement_branching

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        meta = parse_lead_meta(lead.research_notes)
        seq = meta.get("email_sequence") or []
        warm = [s for s in seq if s.get("type") == "warm_follow_up"]
        standard = [s for s in seq if s.get("type") == "follow_up"]
        resolved, branch = apply_engagement_branching(standard, meta, warm or None)
        return {
            "lead_id": lead_id,
            "branch": branch,
            "suppressed": meta.get("suppression", {}).get("active") is False,
            "steps": [
                {
                    "sequence_index": s.sequence_index,
                    "day_offset": s.day_offset,
                    "subject": s.subject,
                    "skipped": s.skipped,
                    "skip_reason": s.skip_reason,
                }
                for s in resolved
            ],
        }

    def list_outreach_roles(self) -> List[Dict[str, Any]]:
        from services.lead_gen.outreach_roles import list_outreach_roles

        return list_outreach_roles()

    def bulk_apply_sequence_template(
        self,
        profile_id: str,
        template_id: str,
        lead_ids: Optional[List[str]] = None,
        *,
        max_leads: int = 50,
    ) -> Dict[str, Any]:
        leads = repo.list_leads(self.db, profile_id=profile_id)
        if lead_ids:
            idset = set(lead_ids)
            leads = [l for l in leads if l.id in idset]
        applied: List[str] = []
        errors: List[str] = []
        for lead in leads[:max_leads]:
            try:
                self.apply_sequence_template(lead.id, template_id)
                applied.append(lead.id)
            except Exception as exc:
                errors.append(f"{lead.id}: {exc}")
        result = {
            "template_id": template_id,
            "applied": len(applied),
            "lead_ids": applied,
            "errors": errors,
        }
        if applied:
            try:
                from services.luminara_reflection import reflect_campaign_run

                stats = self.campaign_analytics(profile_id)
                reflect_campaign_run(profile_id, stats, trigger="bulk_apply_sequence")
            except Exception:
                pass
        return result

    def segment_leads(
        self,
        profile_id: str,
        *,
        industry: Optional[str] = None,
        min_fit: float = 6.0,
        stage: Optional[str] = None,
        warm_only: bool = False,
        exclude_suppressed: bool = True,
    ) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import is_suppressed, parse_lead_meta

        leads = repo.list_leads(self.db, profile_id=profile_id)
        matched: List[Dict[str, Any]] = []
        for lead in leads:
            if float(lead.fit_score or 0) < min_fit:
                continue
            meta = parse_lead_meta(lead.research_notes)
            if exclude_suppressed and is_suppressed(meta):
                continue
            if industry:
                ind = (meta.get("industry") or "").lower()
                if industry.lower() not in ind:
                    continue
            if warm_only and not (meta.get("engagement") or {}).get("warm_branch"):
                continue
            if stage:
                st = (lead.status or "").lower()
                want = stage.lower().replace(" ", "_")
                if st != want and want not in st:
                    continue
            matched.append(
                {
                    "id": lead.id,
                    "business_name": lead.business_name,
                    "industry": meta.get("industry"),
                    "fit_score": lead.fit_score,
                    "status": lead.status,
                    "campaign_id": meta.get("campaign_id"),
                    "warm_branch": (meta.get("engagement") or {}).get("warm_branch"),
                }
            )
        return {"count": len(matched), "leads": matched}

    def campaign_analytics(self, profile_id: str) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import parse_lead_meta
        from services.lead_gen.sequence_scheduler import campaign_performance_summary

        leads = repo.list_leads(self.db, profile_id=profile_id)
        metas = [parse_lead_meta(l.research_notes) for l in leads]
        summary = campaign_performance_summary(metas)
        return {"profile_id": profile_id, "lead_count": len(leads), **summary}

    def check_draft_deliverability(self, lead_id: str) -> Dict[str, Any]:
        from services.lead_gen.lead_metadata import parse_lead_meta
        from services.lead_gen.spam_checker import check_email_copy

        lead = repo.get_lead(self.db, lead_id)
        if not lead:
            raise ValueError(f"Lead not found: {lead_id}")
        meta = parse_lead_meta(lead.research_notes)
        draft = lead.email_draft or ""
        subject = meta.get("draft_subject") or f"Quick idea for {lead.business_name}"
        return check_email_copy(subject, draft)

    def quality_scorecard(
        self,
        profile_id: str,
        *,
        min_fit: float = 5.0,
        industry: Optional[str] = None,
    ) -> Dict[str, Any]:
        from services.lead_gen.list_quality import score_lead_list

        seg = self.segment_leads(
            profile_id, industry=industry, min_fit=min_fit, exclude_suppressed=True
        )
        return score_lead_list(seg.get("leads") or [])

    def process_due_followups(self, profile_id: str) -> Dict[str, Any]:
        """Create approval rows for sequence steps due (day 3+)."""
        from services.lead_gen.lead_metadata import (
            dump_lead_meta,
            is_suppressed,
            parse_lead_meta,
        )
        from services.lead_gen.send_window import in_send_window
        from services.lead_gen.sequence_scheduler import (
            due_followups,
            mark_followup_queued,
        )

        from services.lead_gen.blacklist import is_blacklisted

        if not in_send_window():
            return {
                "queued": 0,
                "items": [],
                "skipped": "outside_send_window",
                "message": "Follow-ups only queue inside your send window (default 09:00–17:00).",
            }

        leads = repo.list_leads(self.db, profile_id=profile_id)
        queued: List[Dict[str, Any]] = []
        for lead in leads:
            meta = parse_lead_meta(lead.research_notes)
            if is_suppressed(meta) or meta.get("sequence_stopped"):
                continue
            if is_blacklisted(email=str(meta.get("email") or "")):
                continue
            for item in due_followups(meta):
                step = int(item.get("step_index", 0))
                body = item.get("body_preview") or "Follow-up — see sequence."
                subject = item.get("subject") or f"Following up — {lead.business_name}"
                approval = ApprovalService(self.db).create_approval(
                    ApprovalType.SEND_EMAIL.value,
                    title=f"Follow-up step {step} → {lead.business_name}",
                    description=f"Scheduled follow-up (day {item.get('day_offset')})",
                    payload={
                        "lead_id": lead.id,
                        "to": meta.get("email") or "",
                        "subject": subject,
                        "body": body,
                        "draft": body,
                        "sequence_step": step,
                    },
                    profile_id=profile_id,
                )
                mark_followup_queued(meta, step, approval.id)
                repo.update_lead(
                    self.db, lead.id, research_notes=dump_lead_meta(meta)
                )
                queued.append(
                    {
                        "lead_id": lead.id,
                        "step_index": step,
                        "approval_id": approval.id,
                    }
                )
        return {"queued": len(queued), "items": queued}

    def outreach_tick(self, profile_id: str) -> Dict[str, Any]:
        from services.lead_gen.outreach_tick import run_outreach_tick

        return run_outreach_tick(
            profile_id=profile_id,
            process_followups_fn=self.process_due_followups,
            list_leads_fn=lambda pid: repo.list_leads(self.db, profile_id=pid),
            apply_gmail_reply_fn=lambda lead_id, **kw: self.record_engagement(
                lead_id,
                1,
                "reply",
                reply_snippet=kw.get("reply_snippet") or kw.get("sender"),
            ),
        )

    def poll_gmail_replies(self, profile_id: str) -> Dict[str, Any]:
        from services.lead_gen.gmail_reply_watcher import poll_gmail_replies

        return poll_gmail_replies(
            profile_id,
            apply_reply_fn=lambda lead_id, **kw: self.record_engagement(
                lead_id,
                1,
                "reply",
                reply_snippet=kw.get("reply_snippet") or kw.get("sender"),
            ),
            list_leads_fn=lambda pid: repo.list_leads(self.db, profile_id=pid),
        )

    def check_sender_domain(self, email: str) -> Dict[str, Any]:
        from services.lead_gen.domain_doctor import check_sender_email

        return check_sender_email(email)

    def campaign_schedule_preview(
        self,
        profile_id: str,
        template_id: str,
        *,
        lead_ids: Optional[List[str]] = None,
        max_leads: int = 20,
    ) -> Dict[str, Any]:
        from services.lead_gen.eager_schedule import campaign_preview
        from services.lead_gen.industry_templates import get_template
        from services.lead_gen.lead_metadata import parse_lead_meta
        from services.lead_gen.sequence_engine import build_template_sequence_payload

        leads = repo.list_leads(self.db, profile_id=profile_id)
        if lead_ids:
            idset = set(lead_ids)
            leads = [l for l in leads if l.id in idset]
        preview_leads: List[Dict[str, Any]] = []
        sequence: List[Dict[str, Any]] = []
        campaign_cfg: Dict[str, Any] = {}
        for lead in leads[:max_leads]:
            notes = parse_lead_meta(lead.research_notes)
            industry = notes.get("industry", "")
            location = notes.get("location", "")
            payload = build_template_sequence_payload(
                template_id,
                business_name=lead.business_name,
                industry=industry,
                location=location,
                meta=notes,
            )
            sequence = payload["sequence"]
            campaign_cfg = {
                "send_days": notes.get("send_days"),
                "send_window_start": notes.get("send_window_start"),
                "send_window_end": notes.get("send_window_end"),
            }
            preview_leads.append(
                {
                    "id": lead.id,
                    "business_name": lead.business_name,
                    "meta": notes,
                }
            )
        if not preview_leads:
            tmpl = get_template(template_id)
            if tmpl:
                sequence = [
                    {
                        "sequence_index": 1,
                        "day_offset": 0,
                        "subject": tmpl.initial_subject_templates[0],
                        "body": "",
                    }
                ]
                for i, s in enumerate(tmpl.follow_ups, start=2):
                    sequence.append(
                        {
                            "sequence_index": i,
                            "day_offset": s.day_offset,
                            "subject": s.subject_template,
                            "body": s.body_template[:200],
                        }
                    )
        return campaign_preview(preview_leads, sequence, campaign=campaign_cfg)

    def validate_sequence_template(self, template_text: str) -> Dict[str, Any]:
        from services.lead_gen.template_placeholders import validate_template

        return validate_template(template_text)

    def list_outreach_blacklist(self) -> Dict[str, Any]:
        from services.lead_gen.blacklist import list_blacklist

        return list_blacklist()

    def add_outreach_blacklist(
        self, *, email: Optional[str] = None, domain: Optional[str] = None
    ) -> Dict[str, Any]:
        from services.lead_gen.blacklist import add_to_blacklist

        return add_to_blacklist(email=email, domain=domain)

    def remove_outreach_blacklist(
        self, *, email: Optional[str] = None, domain: Optional[str] = None
    ) -> Dict[str, Any]:
        from services.lead_gen.blacklist import remove_from_blacklist

        return remove_from_blacklist(email=email, domain=domain)

    def get_send_log(
        self, profile_id: Optional[str] = None, lead_id: Optional[str] = None, limit: int = 50
    ) -> Dict[str, Any]:
        from services.lead_gen.send_log import list_send_records

        return {
            "records": list_send_records(
                profile_id=profile_id, lead_id=lead_id, limit=limit
            )
        }


