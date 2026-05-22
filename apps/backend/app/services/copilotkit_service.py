"""CopilotKit / AG-UI bridge — streams agent events to the Electron renderer."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Dict, List, Optional

logger = logging.getLogger("luminara.copilotkit")

DEMO_MODE = os.environ.get("LUMINARA_COPILOT_DEMO", "0").lower() in (
    "1",
    "true",
    "yes",
)


@dataclass
class AgentState:
    agent_status: str = "ready"
    current_task: Optional[str] = None
    active_employees: List[str] = field(default_factory=list)
    swarm_progress: Dict[str, Any] = field(default_factory=dict)
    pending_approvals: int = 0
    unread_agent: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agentStatus": self.agent_status,
            "currentTask": self.current_task,
            "activeEmployees": self.active_employees,
            "swarmProgress": self.swarm_progress,
            "pendingApprovals": self.pending_approvals,
            "unreadAgent": self.unread_agent,
        }


class CopilotKitService:
    """AG-UI event emitter + action-response coordination."""

    def __init__(self) -> None:
        self._state = AgentState()
        self._subscribers: List[asyncio.Queue[str]] = []
        self._pending_actions: Dict[str, asyncio.Future[Dict[str, Any]]] = {}
        self._lock = asyncio.Lock()

    def get_state(self) -> Dict[str, Any]:
        return self._state.to_dict()

    async def subscribe(self) -> AsyncIterator[str]:
        queue: asyncio.Queue[str] = asyncio.Queue(maxsize=256)
        self._subscribers.append(queue)
        try:
            yield self._format_sse("STATE_SNAPSHOT", {"snapshot": self._state.to_dict()})
            while True:
                event = await queue.get()
                yield event
        finally:
            if queue in self._subscribers:
                self._subscribers.remove(queue)

    async def _broadcast(self, event_type: str, payload: Dict[str, Any]) -> None:
        line = self._format_sse(event_type, payload)
        dead: List[asyncio.Queue[str]] = []
        for q in self._subscribers:
            try:
                q.put_nowait(line)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            self._subscribers.remove(q)

    async def push_state(
        self,
        *,
        agent_status: Optional[str] = None,
        current_task: Optional[str] = None,
        active_employees: Optional[List[str]] = None,
        swarm_progress: Optional[Dict[str, Any]] = None,
        pending_approvals: Optional[int] = None,
        unread: Optional[bool] = None,
        event: Optional[str] = None,
    ) -> None:
        if agent_status is not None:
            self._state.agent_status = agent_status
        if current_task is not None:
            self._state.current_task = current_task
        if active_employees is not None:
            self._state.active_employees = active_employees
        if swarm_progress is not None:
            self._state.swarm_progress = swarm_progress
        if pending_approvals is not None:
            self._state.pending_approvals = pending_approvals
        if unread is not None:
            self._state.unread_agent = unread
        await self._broadcast(
            event or "STATE_SNAPSHOT",
            {"snapshot": self._state.to_dict()},
        )

    async def resolve_action(self, action_id: str, response: Dict[str, Any]) -> bool:
        fut = self._pending_actions.pop(action_id, None)
        if fut and not fut.done():
            fut.set_result(response)
            return True
        return False

    async def wait_for_action(
        self, action_id: str, timeout: float = 600.0
    ) -> Dict[str, Any]:
        loop = asyncio.get_event_loop()
        fut: asyncio.Future[Dict[str, Any]] = loop.create_future()
        self._pending_actions[action_id] = fut
        try:
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            self._pending_actions.pop(action_id, None)

    async def run_agent_turn(
        self,
        messages: List[Dict[str, Any]],
        *,
        thread_id: Optional[str] = None,
        demo: Optional[bool] = None,
    ) -> AsyncIterator[str]:
        thread_id = thread_id or str(uuid.uuid4())
        use_demo = DEMO_MODE if demo is None else demo

        yield self._format_sse("RUN_STARTED", {"threadId": thread_id})

        if use_demo:
            async for chunk in self._demo_script(thread_id):
                yield chunk
        else:
            async for chunk in self._live_agent(messages, thread_id):
                yield chunk

        yield self._format_sse("RUN_FINISHED", {"threadId": thread_id})

    async def _live_agent(
        self, messages: List[Dict[str, Any]], thread_id: str
    ) -> AsyncIterator[str]:
        """Route to OpenCore / Hermes when available; fall back to demo."""
        user_text = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                user_text = str(m.get("content") or "")
                break

        await self.push_state(
            agent_status="busy",
            current_task=user_text[:120] or "Processing request",
            event="agent_thinking",
        )

        try:
            from services.kanban.goal_orchestrator import parse_goal

            parsed = parse_goal(user_text)
            if parsed.kind == "weekly_intelligence":
                from app.services import kanban_service as ksvc

                orch = ksvc.orchestrate_from_goal(
                    user_text,
                    profile_id=parsed.profile_id,
                )
                msg_id = str(uuid.uuid4())
                yield self._text_start(msg_id)
                reply = orch.get("message") or "Weekly intelligence run started."
                for word in reply.split():
                    yield self._text_delta(msg_id, word + " ")
                    await asyncio.sleep(0.03)
                yield self._text_end(msg_id)
                if orch.get("ok") and orch.get("task_ids"):
                    yield await self._emit_tool(
                        "showKanbanUpdate",
                        {
                            "planning": [],
                            "running": [
                                {
                                    "id": tid,
                                    "title": f"Task {i + 1}",
                                    "status": "ready",
                                }
                                for i, tid in enumerate(orch["task_ids"][:3])
                            ],
                            "done": [],
                        },
                    )
                    yield await self._emit_tool(
                        "showSwarmStatus",
                        {
                            "completed": 0,
                            "total": 4,
                            "agents": [
                                {"id": "ga4", "name": "Analytics", "status": "thinking"},
                                {"id": "ads", "name": "Ads", "status": "thinking"},
                                {"id": "seo", "name": "SEO", "status": "thinking"},
                                {"id": "mgr", "name": "Synthesis", "status": "idle"},
                            ],
                        },
                    )
                await self.push_state(
                    agent_status="ready",
                    current_task="Weekly intelligence in progress",
                    active_employees=[
                        "analytics-analyst",
                        "ads-manager",
                        "seo-specialist",
                        "marketing-manager",
                    ],
                    unread=True,
                )
                return
        except Exception as exc:
            logger.debug("Specialized routing skipped: %s", exc)

        try:
            from app.services.copilot_hermes_bridge import copilot_agent_enabled

            if copilot_agent_enabled():
                async for chunk in self._stream_hermes_agent(messages):
                    yield chunk
                return
        except Exception as exc:
            logger.exception("Hermes agent chat failed")
            msg_id = str(uuid.uuid4())
            yield self._text_start(msg_id)
            err = (
                f"Could not run the research agent: {exc}. "
                "Open Settings → Restart backend. "
                "Ensure TAVILY_API_KEY and/or FIRECRAWL_API_KEY are set in ~/.luminara/.env."
            )
            for token in err.split():
                yield self._text_delta(msg_id, token + " ")
                await asyncio.sleep(0.01)
            yield self._text_end(msg_id)
            await self.push_state(agent_status="error", current_task=None)
            return

        allow_plain = os.environ.get(
            "LUMINARA_COPILOT_PLAIN_FALLBACK", "0"
        ).lower() in ("1", "true", "yes")
        if allow_plain:
            try:
                async for chunk in self._stream_ollama_chat(messages):
                    yield chunk
                return
            except Exception as exc:
                logger.warning("Ollama chat failed: %s", exc)

        msg_id = str(uuid.uuid4())
        yield self._text_start(msg_id)
        err = (
            "Agent unavailable. Set API keys in ~/.luminara/.env, restart the backend, "
            "or enable LUMINARA_COPILOT_PLAIN_FALLBACK=1 for local Ollama."
        )
        for token in err.split():
            yield self._text_delta(msg_id, token + " ")
            await asyncio.sleep(0.01)
        yield self._text_end(msg_id)
        await self.push_state(agent_status="error", current_task=None)

    async def _maybe_guarded_outreach(
        self, user_text: str
    ) -> AsyncIterator[str]:
        """Confirmation card before bulk outreach / follow-up queue actions."""
        import asyncio

        from services.luminara_tool_guard import classify_user_message, tool_guard_enabled

        if not tool_guard_enabled():
            return
        profile_id = os.environ.get("LUMINARA_PROFILE", "default")
        guarded = classify_user_message(user_text, profile_id=profile_id)
        if not guarded:
            return

        from app.db.session import session_scope
        from app.services.copilot_outreach_actions import (
            execute_outreach_plan,
            plan_outreach_action,
        )

        with session_scope() as db:
            plan = plan_outreach_action(
                user_text, profile_id=profile_id, db_session=db
            )
        if not plan or plan.get("kind") in ("segment_leads", "send_log"):
            return

        action_id = str(uuid.uuid4())
        yield await self._emit_tool(
            "requestToolConfirmation",
            {
                "actionId": action_id,
                "actionType": plan.get("kind", guarded.kind),
                "title": guarded.title,
                "description": guarded.description,
                "payloadPreview": json.dumps(plan, ensure_ascii=False)[:500],
                "fullPayload": json.dumps(plan, indent=2, ensure_ascii=False)[:4000],
            },
        )
        try:
            resp = await self.wait_for_action(action_id, timeout=600.0)
        except asyncio.TimeoutError:
            msg_id = str(uuid.uuid4())
            yield self._text_start(msg_id)
            yield self._text_delta(msg_id, "Confirmation timed out — action cancelled.")
            yield self._text_end(msg_id)
            return

        msg_id = str(uuid.uuid4())
        yield self._text_start(msg_id)
        if (resp.get("decision") or "").upper() != "APPROVED":
            yield self._text_delta(msg_id, "Cancelled — no changes were made.")
            yield self._text_end(msg_id)
            return

        with session_scope() as db:
            reply = execute_outreach_plan(plan, db_session=db)
        for i in range(0, len(reply), 120):
            yield self._text_delta(msg_id, reply[i : i + 120])
            await asyncio.sleep(0.01)
        yield self._text_end(msg_id)

    async def _stream_hermes_agent(
        self, messages: List[Dict[str, Any]]
    ) -> AsyncIterator[str]:
        """Stream via Hermes AIAgent (web_search, Firecrawl, Tavily, browser tools)."""
        import asyncio

        from app.services.copilot_hermes_bridge import run_copilot_agent_turn

        user_text = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                user_text = str(m.get("content") or "")
                break
        if not user_text.strip():
            raise RuntimeError("Empty user message")

        handled = False
        async for chunk in self._maybe_guarded_outreach(user_text):
            handled = True
            yield chunk
        if handled:
            return

        history = [
            {"role": m.get("role"), "content": str(m.get("content") or "")}
            for m in messages
            if m.get("role") in ("user", "assistant", "system")
        ]

        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[tuple | None] = asyncio.Queue()

        def on_preflight_tool(tool_call_id: str, name: str, args: Dict[str, Any]) -> None:
            loop.call_soon_threadsafe(
                queue.put_nowait, ("tool", tool_call_id, name, args or {})
            )

        from app.services.copilot_hermes_bridge import run_preflight_for_message

        preflight_context = ""
        if os.environ.get("LUMINARA_COPILOT_AUTO_PREFLIGHT", "1").lower() not in (
            "0",
            "false",
            "no",
        ):
            try:
                preflight_context = await asyncio.to_thread(
                    run_preflight_for_message,
                    user_text,
                    tool_start_callback=on_preflight_tool,
                )
            except Exception as exc:
                logger.warning("Preflight failed: %s", exc)

        while True:
            try:
                item = queue.get_nowait()
            except asyncio.QueueEmpty:
                break
            if item and item[0] == "tool":
                _, tc_id, name, args = item
                yield await self._emit_tool(
                    "showAgentTool",
                    {
                        "toolCallId": tc_id,
                        "name": name,
                        "args": args,
                        "auto": True,
                    },
                )

        msg_id = str(uuid.uuid4())
        yield self._text_start(msg_id)

        streamed_text = False

        def on_delta(delta: str) -> None:
            nonlocal streamed_text
            if delta:
                streamed_text = True
                loop.call_soon_threadsafe(queue.put_nowait, ("text", delta))

        def on_tool_start(tool_call_id: str, name: str, args: Dict[str, Any]) -> None:
            loop.call_soon_threadsafe(
                queue.put_nowait, ("tool", tool_call_id, name, args or {})
            )

        async def producer() -> None:
            try:
                final = await asyncio.to_thread(
                    run_copilot_agent_turn,
                    user_text,
                    history,
                    stream_callback=on_delta,
                    tool_start_callback=on_tool_start,
                    preflight_context=preflight_context,
                )
                loop.call_soon_threadsafe(queue.put_nowait, ("final", final or ""))
            except Exception as exc:
                loop.call_soon_threadsafe(queue.put_nowait, ("error", str(exc)))
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        task = asyncio.create_task(producer())
        agent_error: Optional[str] = None
        pending_final = ""
        try:
            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=0.25)
                except asyncio.TimeoutError:
                    if task.done():
                        break
                    continue
                if item is None:
                    break
                kind = item[0]
                if kind == "text":
                    yield self._text_delta(msg_id, str(item[1]))
                elif kind == "final":
                    pending_final = str(item[1] or "")
                elif kind == "tool":
                    _, tc_id, name, args = item
                    yield await self._emit_tool(
                        "showAgentTool",
                        {
                            "toolCallId": tc_id,
                            "name": name,
                            "args": args,
                        },
                    )
                elif kind == "error":
                    agent_error = str(item[1])
            await task
            if task.cancelled():
                raise RuntimeError("Agent task cancelled")
            exc = task.exception()
            if exc is not None:
                raise exc
        finally:
            if not task.done():
                task.cancel()

        if agent_error:
            raise RuntimeError(agent_error)

        if not streamed_text and pending_final.strip():
            chunk_size = 80
            text = pending_final.strip()
            for i in range(0, len(text), chunk_size):
                yield self._text_delta(msg_id, text[i : i + chunk_size])

        yield self._text_end(msg_id)
        await self.push_state(agent_status="ready", current_task=None, unread=True)

    async def _stream_ollama_chat(
        self, messages: List[Dict[str, Any]]
    ) -> AsyncIterator[str]:
        """Plain Ollama chat (no tools) — fallback when agent path is unavailable."""
        import httpx

        from app.state import get_app_state

        state = get_app_state()
        await state.ollama.ping()
        if not state.ollama.reachable:
            raise RuntimeError(
                state.ollama.last_error
                or f"Ollama not reachable at {state.ollama.base_url}"
            )

        resolved = state.ollama.resolve_model("luminara-brain-fast")
        model = (
            resolved.get("resolved")
            if resolved.get("already_installed")
            else state.ollama.default_model
        )
        if not model:
            raise RuntimeError("No Ollama model installed")

        ollama_messages: List[Dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "You are Luminara, a marketing operations assistant. "
                    "Answer clearly; note when live web verification is unavailable."
                ),
            }
        ]
        for m in messages:
            role = m.get("role")
            if role in ("user", "assistant", "system"):
                ollama_messages.append(
                    {"role": str(role), "content": str(m.get("content") or "")}
                )

        msg_id = str(uuid.uuid4())
        yield self._text_start(msg_id)

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(300.0, connect=10.0)
        ) as client:
            async with client.stream(
                "POST",
                f"{state.ollama.base_url.rstrip('/')}/api/chat",
                json={"model": model, "messages": ollama_messages, "stream": True},
            ) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        chunk = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    delta = (chunk.get("message") or {}).get("content") or ""
                    if delta:
                        yield self._text_delta(msg_id, delta)
                    if chunk.get("done"):
                        break

        yield self._text_end(msg_id)
        await self.push_state(agent_status="ready", current_task=None, unread=True)

    async def _demo_script(self, thread_id: str) -> AsyncIterator[str]:
        """Scripted demo: all generative UI action types in sequence."""
        await self.push_state(
            agent_status="busy",
            current_task="Running marketing team demo",
            active_employees=["lead-gen-specialist", "marketing-manager", "analytics-analyst"],
            event="agent_started",
        )

        intro_id = str(uuid.uuid4())
        yield self._text_start(intro_id)
        intro = (
            "Welcome to Luminara. I'll walk you through what your marketing team "
            "can surface live in chat — leads, approvals, reports, and swarm status."
        )
        for token in intro.split():
            yield self._text_delta(intro_id, token + " ")
            await asyncio.sleep(0.04)
        yield self._text_end(intro_id)

        await asyncio.sleep(0.3)
        yield await self._emit_tool(
            "showLeadCard",
            {
                "businessName": "Harbour & Co. Dental",
                "website": "https://harbourdental.example",
                "industry": "Healthcare",
                "fitScore": 9,
                "researchNotes": "Strong local SEO, no paid search — high intent for agency support.",
            },
        )

        await asyncio.sleep(0.5)
        action_id = str(uuid.uuid4())
        yield await self._emit_tool(
            "requestApproval",
            {
                "actionId": action_id,
                "actionType": "SEND_EMAIL",
                "title": "Send outreach email",
                "description": "Cold email to Harbour & Co. Dental decision maker",
                "payloadPreview": "Subject: Quick win for Harbour Dental local visibility…",
                "fullPayload": "Subject: Quick win for Harbour Dental local visibility\n\nHi Sarah,\nWe noticed…",
            },
            wait=True,
        )
        async def _auto_approve() -> None:
            await asyncio.sleep(45.0)
            await self.resolve_action(
                action_id, {"decision": "APPROVED", "note": "demo-auto"}
            )

        asyncio.create_task(_auto_approve())
        try:
            await asyncio.wait_for(self.wait_for_action(action_id), timeout=120.0)
        except asyncio.TimeoutError:
            await self.resolve_action(action_id, {"decision": "timeout"})

        await asyncio.sleep(0.4)
        yield await self._emit_tool(
            "showWeeklyReport",
            {
                "sessions": {"value": 12480, "delta": 8.2, "trend": "up"},
                "conversions": {"value": 342, "delta": -2.1, "trend": "down"},
                "adSpend": {"value": 4200, "delta": 5.0, "trend": "up"},
                "topQuery": {"value": "emergency dentist near me", "delta": 0, "trend": "flat"},
            },
        )

        await asyncio.sleep(0.4)
        yield await self._emit_tool(
            "showActionQueue",
            {
                "actions": [
                    {"id": "a1", "type": "SEO", "title": "Publish FAQ schema", "impact": "HIGH", "risk": "LOW"},
                    {"id": "a2", "type": "ADS", "title": "Pause underperforming ad set", "impact": "MEDIUM", "risk": "LOW"},
                    {"id": "a3", "type": "EMAIL", "title": "Send nurture sequence", "impact": "HIGH", "risk": "MEDIUM"},
                    {"id": "a4", "type": "CONTENT", "title": "Refresh service page copy", "impact": "MEDIUM", "risk": "LOW"},
                    {"id": "a5", "type": "REPORT", "title": "Export client PDF", "impact": "LOW", "risk": "LOW"},
                ],
            },
        )

        await self.push_state(
            swarm_progress={
                "completed": 3,
                "total": 7,
                "agents": [
                    {"id": "lead-gen", "name": "Lead Gen", "status": "done"},
                    {"id": "seo", "name": "SEO", "status": "thinking"},
                    {"id": "ads", "name": "Ads", "status": "executing"},
                    {"id": "content", "name": "Content", "status": "idle"},
                ],
            },
            event="swarm_progress",
        )
        yield await self._emit_tool(
            "showSwarmStatus",
            {
                "completed": 3,
                "total": 7,
                "agents": [
                    {"id": "lead-gen", "name": "Lead Gen", "status": "done"},
                    {"id": "seo", "name": "SEO", "status": "thinking"},
                    {"id": "ads", "name": "Ads", "status": "executing"},
                    {"id": "content", "name": "Content", "status": "idle"},
                ],
            },
        )

        outro_id = str(uuid.uuid4())
        yield self._text_start(outro_id)
        outro = "Demo complete. Connect live agents via OpenCore CLI when ready."
        for token in outro.split():
            yield self._text_delta(outro_id, token + " ")
            await asyncio.sleep(0.03)
        yield self._text_end(outro_id)

        await self.push_state(
            agent_status="ready",
            current_task=None,
            unread=True,
            event="agent_done",
        )

    async def _emit_tool(
        self, name: str, args: Dict[str, Any], *, wait: bool = False
    ) -> str:
        tool_id = str(uuid.uuid4())
        events = [
            self._format_sse(
                "TOOL_CALL_START",
                {"toolCallId": tool_id, "toolCallName": name, "parentMessageId": None},
            ),
            self._format_sse(
                "TOOL_CALL_ARGS",
                {"toolCallId": tool_id, "delta": json.dumps(args)},
            ),
            self._format_sse("TOOL_CALL_END", {"toolCallId": tool_id}),
        ]
        if wait and args.get("actionId"):
            await self._broadcast(
                "approval_needed",
                {"actionId": args["actionId"], "toolCallName": name},
            )
        return events[0] + events[1] + events[2]

    @staticmethod
    def _format_sse(event_type: str, payload: Dict[str, Any]) -> str:
        body = {"type": event_type, **payload}
        return f"data: {json.dumps(body, ensure_ascii=False)}\n\n"

    @staticmethod
    def _text_start(message_id: str) -> str:
        return CopilotKitService._format_sse(
            "TEXT_MESSAGE_START",
            {"messageId": message_id, "role": "assistant"},
        )

    @staticmethod
    def _text_delta(message_id: str, delta: str) -> str:
        return CopilotKitService._format_sse(
            "TEXT_MESSAGE_CONTENT",
            {"messageId": message_id, "delta": delta},
        )

    @staticmethod
    def _text_end(message_id: str) -> str:
        return CopilotKitService._format_sse(
            "TEXT_MESSAGE_END",
            {"messageId": message_id},
        )


_service: Optional[CopilotKitService] = None


def get_copilotkit_service() -> CopilotKitService:
    global _service
    if _service is None:
        _service = CopilotKitService()
    return _service
