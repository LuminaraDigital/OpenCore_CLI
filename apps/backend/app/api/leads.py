"""Lead pipeline routes."""



from __future__ import annotations

import os

from typing import List, Optional



from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session



from app.db import repositories as repo

from app.db.session import get_db

from app.schemas import (
    ApplyEmailVariantRequest,
    ApplyTemplateRequest,
    AssignIndustryCampaignsRequest,
    BatchResearchRequest,
    BulkApplyTemplateRequest,
    BulkApproveEmailsRequest,
    DraftEmailRequest,
    GenerateSequenceRequest,
    IntakeBusinessRequest,
    LaunchAbTestRequest,
    LeadStatusUpdate,
    RecordEngagementRequest,
    ResearchIcpRequest,
    ScheduleFollowupsRequest,
    ScoreConversationRequest,
    SegmentLeadsRequest,
    SetEmailTemplateRequest,
    SuppressLeadRequest,
    CampaignPreviewRequest,
    DomainDoctorRequest,
    ValidateTemplateRequest,
    BlacklistMutationRequest,
)

from app.services.leads_service import LeadsService

from services.lead_gen.models import STAGE_TO_DB_STATUS



router = APIRouter(prefix="/leads", tags=["leads"])





def _lead_dict(lead) -> dict:
    import json

    from services.lead_gen.lead_metadata import is_suppressed, parse_lead_meta
    from services.lead_gen.sequence_engine import should_queue_lead

    meta = parse_lead_meta(lead.research_notes)
    sup = meta.get("suppression") or {}
    eng = meta.get("engagement") or {}
    return {
        "id": lead.id,
        "profile_id": lead.profile_id,
        "business_name": lead.business_name,
        "website": lead.website,
        "fit_score": lead.fit_score,
        "status": lead.status,
        "research_notes": lead.research_notes,
        "email_draft": lead.email_draft,
        "created_at": lead.created_at.isoformat(),
        "updated_at": lead.updated_at.isoformat(),
        "industry": meta.get("industry"),
        "location": meta.get("location"),
        "campaign_id": meta.get("campaign_id"),
        "sequence_template_id": meta.get("sequence_template_id"),
        "suppressed": is_suppressed(meta),
        "suppression_reason": sup.get("reason"),
        "warm_branch": bool(eng.get("warm_branch")),
        "ab_variant": (meta.get("ab_test") or {}).get("variant"),
        "queueable": should_queue_lead(meta),
    }





@router.post("/batch-research")

async def batch_research(body: BatchResearchRequest, db: Session = Depends(get_db)):

    svc = LeadsService(db)

    try:

        return svc.start_batch_research(body.profile_id, body.batch_size)

    except FileNotFoundError as exc:

        raise HTTPException(status_code=404, detail=str(exc)) from exc





@router.post("/intake")
async def intake_business(body: IntakeBusinessRequest, db: Session = Depends(get_db)):
    svc = LeadsService(db)
    profile_id = os.environ.get("LUMINARA_PROFILE", "default")
    try:
        return svc.intake_business(
            profile_id,
            website=body.website,
            business_name=body.business_name,
            location=body.location,
            industry=body.industry,
            auto_draft=body.auto_draft,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/research-status/{job_id}")

async def research_status(job_id: str, db: Session = Depends(get_db)):

    svc = LeadsService(db)

    try:

        return svc.research_status(job_id)

    except ValueError as exc:

        raise HTTPException(status_code=404, detail=str(exc)) from exc





@router.post("/research-icp")

async def research_icp(body: ResearchIcpRequest, db: Session = Depends(get_db)):

    svc = LeadsService(db)

    try:

        return svc.run_icp_research(body.profile_id)

    except FileNotFoundError as exc:

        raise HTTPException(status_code=404, detail=str(exc)) from exc





@router.get("")

async def list_leads(

    profile_id: Optional[str] = None,

    min_fit: Optional[float] = None,

    db: Session = Depends(get_db),

):

    rows = repo.list_leads(db, profile_id=profile_id, min_fit=min_fit)

    return {"leads": [_lead_dict(r) for r in rows]}





@router.post("/{lead_id}/personalise-email")

async def personalise_email(

    lead_id: str,

    body: DraftEmailRequest,

    db: Session = Depends(get_db),

):

    svc = LeadsService(db)

    try:

        return svc.personalise_email(
            lead_id,
            body.context,
            outreach_goal=body.outreach_goal,
            outreach_role_id=body.outreach_role_id,
            example_messages=body.example_messages,
            email_template_id=body.email_template_id,
        )

    except ValueError as exc:

        raise HTTPException(status_code=404, detail=str(exc)) from exc





@router.post("/{lead_id}/draft-email")

async def draft_email(

    lead_id: str,

    body: DraftEmailRequest,

    db: Session = Depends(get_db),

):

    return await personalise_email(lead_id, body, db)


@router.post("/{lead_id}/personalise-email-variants")
async def personalise_email_variants(
    lead_id: str,
    body: DraftEmailRequest,
    db: Session = Depends(get_db),
):
    svc = LeadsService(db)
    try:
        return svc.personalise_email_variants(
            lead_id,
            body.context,
            outreach_goal=body.outreach_goal,
            outreach_role_id=body.outreach_role_id,
            example_messages=body.example_messages,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{lead_id}/apply-email-variant")
async def apply_email_variant(
    lead_id: str,
    body: ApplyEmailVariantRequest,
    db: Session = Depends(get_db),
):
    svc = LeadsService(db)
    try:
        return svc.apply_email_variant(
            lead_id,
            angle=body.angle,
            markdown=body.markdown,
            subject_variants=body.subject_variants,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{lead_id}/score")

async def score_lead(

    lead_id: str,

    body: ScoreConversationRequest,

    db: Session = Depends(get_db),

):

    svc = LeadsService(db)

    try:

        return svc.score_conversation(

            lead_id, transcript=body.transcript, thread=body.thread

        )

    except ValueError as exc:

        raise HTTPException(status_code=404, detail=str(exc)) from exc





@router.post("/{lead_id}/score-conversation")

async def score_conversation(

    lead_id: str,

    body: ScoreConversationRequest,

    db: Session = Depends(get_db),

):

    return await score_lead(lead_id, body, db)





@router.post("/{lead_id}/generate-sequence")

async def generate_sequence(

    lead_id: str,

    body: GenerateSequenceRequest,

    db: Session = Depends(get_db),

):

    svc = LeadsService(db)

    try:

        return svc.generate_sequence(lead_id)

    except ValueError as exc:

        raise HTTPException(status_code=400, detail=str(exc)) from exc





@router.post("/bulk-approve-emails")

async def bulk_approve_emails(

    body: BulkApproveEmailsRequest,

    db: Session = Depends(get_db),

):

    svc = LeadsService(db)

    return svc.bulk_approve_emails(body.profile_id, body.lead_ids)





@router.get("/pipeline")

async def pipeline(profile_id: Optional[str] = None, db: Session = Depends(get_db)):

    svc = LeadsService(db)

    if profile_id:

        return {"pipeline": svc.pipeline.get_pipeline_summary(profile_id)}

    return {"pipeline": repo.pipeline_summary(db, profile_id=profile_id)}





@router.get("/attention")

async def leads_attention(profile_id: Optional[str] = None, db: Session = Depends(get_db)):

    svc = LeadsService(db)

    rows = svc.pipeline.get_leads_requiring_attention(profile_id)

    return {"leads": [_lead_dict(r) for r in rows]}





@router.post("/{lead_id}/update-status")

async def update_status(

    lead_id: str,

    body: LeadStatusUpdate,

    db: Session = Depends(get_db),

):

    svc = LeadsService(db)

    stage = body.stage or body.status

    if stage:

        try:

            row = svc.pipeline.move_to_stage(lead_id, stage.upper(), body.notes)  # type: ignore[arg-type]

            return _lead_dict(row)

        except ValueError as exc:

            raise HTTPException(status_code=404, detail=str(exc)) from exc

    row = repo.update_lead(db, lead_id, status=body.status)

    if not row:

        raise HTTPException(status_code=404, detail="Lead not found")

    return _lead_dict(row)


@router.get("/sequences/templates")
async def list_sequence_templates(db: Session = Depends(get_db)):
    return {"templates": LeadsService(db).list_sequence_templates()}


@router.post("/campaigns/assign-by-industry")
async def assign_by_industry(
    body: AssignIndustryCampaignsRequest,
    db: Session = Depends(get_db),
):
    return LeadsService(db).assign_campaigns_by_industry(body.profile_id)


@router.post("/campaigns/ab-test")
async def launch_ab_test(body: LaunchAbTestRequest, db: Session = Depends(get_db)):
    svc = LeadsService(db)
    return svc.launch_ab_test(
        body.profile_id,
        body.lead_ids,
        variant_a=body.variant_a_template,
        variant_b=body.variant_b_template,
        name=body.name,
    )


@router.get("/campaigns/ab-test/{test_id}")
async def ab_test_results(test_id: str, db: Session = Depends(get_db)):
    svc = LeadsService(db)
    try:
        return svc.evaluate_ab_test(test_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{lead_id}/engagement")
async def record_engagement(
    lead_id: str,
    body: RecordEngagementRequest,
    db: Session = Depends(get_db),
):
    svc = LeadsService(db)
    try:
        return svc.record_engagement(lead_id, body.step_index, body.event_type)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{lead_id}/suppress")
async def suppress_lead(
    lead_id: str,
    body: SuppressLeadRequest,
    db: Session = Depends(get_db),
):
    svc = LeadsService(db)
    try:
        return svc.suppress_lead(lead_id, body.reason)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{lead_id}/apply-template")
async def apply_template(
    lead_id: str,
    body: ApplyTemplateRequest,
    db: Session = Depends(get_db),
):
    svc = LeadsService(db)
    try:
        return svc.apply_sequence_template(lead_id, body.template_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{lead_id}/sequence-branch")
async def sequence_branch(lead_id: str, db: Session = Depends(get_db)):
    svc = LeadsService(db)
    try:
        return svc.resolve_sequence_for_lead(lead_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/outreach/roles")
async def list_outreach_roles(db: Session = Depends(get_db)):
    return {"roles": LeadsService(db).list_outreach_roles()}


@router.post("/sequences/bulk-apply")
async def bulk_apply_template(body: BulkApplyTemplateRequest, db: Session = Depends(get_db)):
    return LeadsService(db).bulk_apply_sequence_template(
        body.profile_id,
        body.template_id,
        body.lead_ids,
        max_leads=body.max_leads,
    )


@router.post("/segment")
async def segment_leads(body: SegmentLeadsRequest, db: Session = Depends(get_db)):
    return LeadsService(db).segment_leads(
        body.profile_id,
        industry=body.industry,
        min_fit=body.min_fit,
        stage=body.stage,
        warm_only=body.warm_only,
        exclude_suppressed=body.exclude_suppressed,
    )


@router.get("/campaigns/analytics")
async def campaign_analytics(profile_id: str, db: Session = Depends(get_db)):
    return LeadsService(db).campaign_analytics(profile_id)


@router.post("/followups/process-due")
async def process_due_followups(body: ScheduleFollowupsRequest, db: Session = Depends(get_db)):
    return LeadsService(db).process_due_followups(body.profile_id)


@router.get("/email-templates")
async def list_email_templates():
    from services.email.template_renderer import list_templates

    return {"templates": list_templates()}


@router.get("/{lead_id}/email-html")
async def lead_email_html(lead_id: str, template_id: Optional[str] = None, db: Session = Depends(get_db)):
    try:
        return LeadsService(db).render_lead_email_html(lead_id, template_id=template_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{lead_id}/email-template")
async def set_lead_email_template(
    lead_id: str,
    body: SetEmailTemplateRequest,
    db: Session = Depends(get_db),
):
    try:
        return LeadsService(db).set_lead_email_template(lead_id, body.template_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{lead_id}/check-draft")
async def check_draft(lead_id: str, db: Session = Depends(get_db)):
    try:
        return LeadsService(db).check_draft_deliverability(lead_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/quality-scorecard")
async def quality_scorecard(
    profile_id: str,
    min_fit: float = 5.0,
    industry: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return LeadsService(db).quality_scorecard(
        profile_id, min_fit=min_fit, industry=industry
    )


@router.get("/send-log")
async def send_log(
    profile_id: Optional[str] = None,
    lead_id: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    return LeadsService(db).get_send_log(profile_id=profile_id, lead_id=lead_id, limit=limit)


@router.post("/outreach/tick")
async def outreach_tick(body: ScheduleFollowupsRequest, db: Session = Depends(get_db)):
    return LeadsService(db).outreach_tick(body.profile_id)


@router.post("/campaigns/preview")
async def campaign_preview(body: CampaignPreviewRequest, db: Session = Depends(get_db)):
    return LeadsService(db).campaign_schedule_preview(
        body.profile_id,
        body.template_id,
        lead_ids=body.lead_ids,
        max_leads=body.max_leads,
    )


@router.post("/domain-doctor")
async def domain_doctor(body: DomainDoctorRequest, db: Session = Depends(get_db)):
    return LeadsService(db).check_sender_domain(body.email)


@router.post("/templates/validate")
async def validate_template(body: ValidateTemplateRequest, db: Session = Depends(get_db)):
    return LeadsService(db).validate_sequence_template(body.template_text)


@router.get("/blacklist")
async def get_blacklist(db: Session = Depends(get_db)):
    return LeadsService(db).list_outreach_blacklist()


@router.post("/blacklist")
async def add_blacklist(body: BlacklistMutationRequest, db: Session = Depends(get_db)):
    return LeadsService(db).add_outreach_blacklist(email=body.email, domain=body.domain)


@router.delete("/blacklist")
async def remove_blacklist(
    email: Optional[str] = None,
    domain: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return LeadsService(db).remove_outreach_blacklist(email=email, domain=domain)


