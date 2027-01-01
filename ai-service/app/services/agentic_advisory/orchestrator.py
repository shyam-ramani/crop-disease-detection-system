"""Runs one advisory from start to end: check the prediction, collect context, gather evidence, build, check again.

The order is fixed and there is no loop. Each tool runs at most once, has a time limit, and may fail without stopping the rest.
"""

import hashlib
import logging
import time
import traceback
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

from app.schemas.advisory import (AdvisoryRequest, AdvisoryResponse, ContextReport, RegionalContext, ResearchCandidate, SoilReport, ToolStep,
                                  WeatherReport, WeatherSection, WithheldClaim)
from app.services.agentic_advisory import prediction_context, recommendation_synthesizer as synthesizer, safety_validator, soil_agent
from app.services.agentic_advisory.configuration import (ADVISORY_CACHE_SECONDS, ENGINE_VERSION, MAX_LINK_CHECKS, MAX_NONCES, MAX_TOOL_CALLS,
                                                         RESEARCH_CACHE_SECONDS, SIGNATURE_MAX_AGE_SECONDS, TOOL_SECONDS, TOTAL_SECONDS, AdvisoryConfig)
from app.services.agentic_advisory.knowledge_retrieval import Evidence, retrieve
from app.services.agentic_advisory.limits import RateLimiter, TtlCache, UsedOnce
from app.services.agentic_advisory.planner import Claude, Planner, PlannerError
from app.services.agentic_advisory.research_agent import EuropePmc, ResearchAgent, ResearchError
from app.services.agentic_advisory.source_verification import check_links, citation, register_hosts
from app.services.agentic_advisory.texts import text
from app.services.agentic_advisory.weather_agent import OpenMeteo, WeatherAgent, WeatherError
from app.services.knowledge import KnowledgeBase

logger = logging.getLogger("ai_service.advisory")
_STATUS = {"REVIEW_REQUIRED": "EXPERT_REVIEW_REQUIRED", "NOT_ELIGIBLE": "NOT_ELIGIBLE", "NO_APPROVED_GUIDANCE": "INSUFFICIENT_EVIDENCE"}
_FARM_FIELDS = ("state", "district", "crop_stage", "sowing_date", "variety", "irrigation_method", "soil_type")


class _Tools:
    """Runs the tools of one advisory and writes down what happened."""

    def __init__(self) -> None:
        self.steps: List[ToolStep] = []
        self.deadline = time.monotonic() + TOTAL_SECONDS

    def limit(self) -> float:
        """When the tool that starts now has to stop."""
        return min(self.deadline, time.monotonic() + TOOL_SECONDS)

    def skip(self, tool: str, reason: str) -> None:
        self.steps.append(ToolStep(tool=tool, status="SKIPPED", reason=reason, duration_ms=0.0))

    def run(self, tool: str, work: Callable[[], Any]) -> Any:
        """None if the tool failed. Its error never reaches the caller."""
        if sum(s.status != "SKIPPED" for s in self.steps) >= MAX_TOOL_CALLS or time.monotonic() >= self.deadline:
            self.skip(tool, "LIMIT_REACHED")
            return None
        started, reason, value = time.perf_counter(), None, None
        try:
            value = work()
        except (WeatherError, ResearchError) as exc:
            reason = exc.code
        except Exception as exc:  # a broken connector must not break the advisory
            # The text of an error can hold values of the farm, so only its kind and place are logged.
            place = traceback.extract_tb(exc.__traceback__)[-1]
            logger.error("advisory_tool_failed tool=%s type=%s at=%s:%s", tool, type(exc).__name__, place.name, place.lineno)
            reason = "INTERNAL_ERROR"
        self.steps.append(ToolStep(tool=tool, status="FAILED" if reason else "DONE", reason=reason,
                                   duration_ms=round((time.perf_counter() - started) * 1000, 1)))
        return value

    def reason(self, tool: str) -> Optional[str]:
        return next((s.reason for s in self.steps if s.tool == tool), "NOT_PLANNED")


class AdvisoryService:
    def __init__(self, config: AdvisoryConfig, weather: Optional[WeatherAgent] = None, research: Optional[ResearchAgent] = None,
                 planner: Optional[Planner] = None) -> None:
        self.config = config
        self._weather, self._research = weather or WeatherAgent(None), research or ResearchAgent(None)
        self._planner = planner or Planner()
        self._links = TtlCache(RESEARCH_CACHE_SECONDS)
        self._answers = TtlCache(ADVISORY_CACHE_SECONDS)
        # A timestamp may be off in both directions, so a signed request stays valid for up to twice the limit.
        self._nonces = UsedOnce(2 * SIGNATURE_MAX_AGE_SECONDS + 1, MAX_NONCES)
        self._all_calls = RateLimiter(config.requests_per_minute)
        self._farmer_calls = RateLimiter(config.farmer_requests_per_minute)

    @classmethod
    def from_config(cls, config: AdvisoryConfig) -> "AdvisoryService":
        model = None
        if config.llm_provider == "anthropic" and config.llm_api_key:
            try:
                model = Claude(config.llm_api_key, config.llm_model)
            except PlannerError as exc:
                logger.warning("advisory_planner_unavailable reason=%s", exc.code)
        return cls(config, WeatherAgent(OpenMeteo() if config.weather_provider == "open_meteo" else None),
                   ResearchAgent(EuropePmc() if config.search_provider == "europe_pmc" else None), Planner(model, config.llm_daily_tokens))

    def first_use(self, nonce: str) -> bool:
        return self._nonces.first(nonce)

    def allow(self, farmer_id: str) -> bool:
        return self._farmer_calls.allow(hashlib.sha256(farmer_id.encode()).hexdigest()) and self._all_calls.allow()

    def advise_once(self, kb: KnowledgeBase, request: AdvisoryRequest, body: bytes) -> Tuple[AdvisoryResponse, bool]:
        """The same content within a few minutes gets the same advisory, so the backend may ask again with a new signature."""
        return self._answers.get_or_make(hashlib.sha256(body).hexdigest(), lambda: self.advise(kb, request))

    def advise(self, kb: KnowledgeBase, request: AdvisoryRequest, now: Optional[datetime] = None) -> AdvisoryResponse:
        now, tools = now or datetime.now(timezone.utc), _Tools()
        decision = prediction_context.check(kb, request, now)
        entry = decision.entry
        if entry is None and self.config.research_mode and prediction_context.draft_allowed(decision):
            entry = kb.entries[kb.index["model_class_map"][request.prediction.crop][request.prediction.disease]["disease_ids"][0]]
        soil = tools.run("soil", lambda: soil_agent.assess(request.farm_context, now.date())) or SoilReport(values=[])
        if entry is None:
            return self._refusal(kb, request, _STATUS[decision.status], decision.reasons, decision.warnings, soil, tools, now)
        evidence = tools.run("knowledge_base", lambda: retrieve(kb, entry))
        if evidence is None:
            return self._refusal(kb, request, "INSUFFICIENT_EVIDENCE", ["KNOWLEDGE_UNAVAILABLE"], decision.warnings, soil, tools, now)
        return self._build(kb, request, entry, decision.reasons, decision.warnings, soil, evidence, tools, now)

    def _gather(self, kb: KnowledgeBase, request: AdvisoryRequest, entry: Dict[str, Any], evidence: Evidence, wanted: Tuple[str, ...], tools: _Tools,
                now: datetime) -> Tuple[Optional[WeatherReport], List[ResearchCandidate], Dict[str, str]]:
        farm, weather, papers, links = request.farm_context, None, [], {}
        for tool in wanted:
            if tool == "weather":
                reason = self._weather.skip_reason(farm.state, farm.district, request.consent.district_weather)
                if reason:
                    tools.skip(tool, reason)
                else:
                    weather = tools.run(tool, lambda: self._weather.report(farm.district, now, tools.limit()))
            elif tool == "research":
                reason = self._research.skip_reason()
                if reason:
                    tools.skip(tool, reason)
                else:
                    papers = tools.run(tool, lambda: self._research.papers(entry, now, tools.limit())) or []
            elif not self.config.check_sources:
                tools.skip(tool, "SOURCE_CHECK_TURNED_OFF")
            else:
                ids = list(dict.fromkeys(s for c in evidence.steps for s in c.source_ids))[:MAX_LINK_CHECKS]
                links = tools.run(tool, lambda: check_links(kb, ids, register_hosts(kb), self._links, tools.limit())) or {}
        return weather, papers, links

    def _build(self, kb: KnowledgeBase, request: AdvisoryRequest, entry: Dict[str, Any], reasons: List[str], warnings: List[str], soil: SoilReport,
               evidence: Evidence, tools: _Tools, now: datetime) -> AdvisoryResponse:
        farm, wishes, language, soil_ready = request.farm_context, request.preferences, request.preferences.language, soil_agent.usable(soil)
        withheld = [*evidence.withheld, *((c.claim_id, "SOIL_TEST_MISSING") for c in evidence.steps if synthesizer.soil_missing(c.claim_id, soil_ready))]
        if len(withheld) == len(evidence.withheld) + len(evidence.steps):
            # Nothing can be advised. Papers may still help the expert, so only that tool runs.
            papers = self._gather(kb, request, entry, evidence, ("research",), tools, now)[1]
            return self._refusal(kb, request, "INSUFFICIENT_EVIDENCE", [*reasons, "NO_USABLE_STEP"], warnings, soil, tools, now, withheld, papers)
        plan, problem = self._planner.plan(request.prediction.crop, farm.crop_stage, [(c.claim_id, c.text) for c in evidence.steps],
                                           [c.text for c in evidence.conditions], tools.deadline)
        if problem:
            logger.warning("advisory_planner_not_used reason=%s", problem)
        weather, papers, links = self._gather(kb, request, entry, evidence, plan.tools, tools, now)
        steps = sorted(evidence.steps, key=lambda c: plan.claim_order.index(c.claim_id))
        sections = synthesizer.sections(kb, entry, steps, farm.crop_stage, soil_ready, language, links)
        shown = sections.prevention if wishes.include_prevention else []
        monitoring = synthesizer.monitoring(kb, evidence, language) if wishes.include_monitoring else None
        section = WeatherSection(status="AVAILABLE" if weather else "NOT_AVAILABLE", reason=None if weather else tools.reason("weather"), report=weather,
                                 documented_conditions=[synthesizer.statement(kb, c) for c in evidence.conditions] if weather else [])
        cited = [*sections.immediate, *shown, *sections.soil, *section.documented_conditions,
                 *(monitoring.signs_to_look_for + monitoring.documented_stage if monitoring else [])]
        codes = [*warnings, *(["SOURCES_DISAGREE"] if "GUJARAT_EVIDENCE_CONFLICTS" in reasons or any(r == "CONFLICTING" for _, r in withheld) else []),
                 *(["SOIL_TEST_MISSING"] if any(r == "SOIL_TEST_MISSING" for _, r in withheld) else []), "WEATHER_IS_NO_PROOF" if weather else "WEATHER_MISSING"]
        status = "DRAFT_FOR_EXPERT_REVIEW" if reasons else "AVAILABLE"
        response = AdvisoryResponse(
            **self._common(kb, request, soil, tools, now, codes), status=status, reasons=reasons, message=text("status", status, language),
            disease_name=entry["display_name"],
            context_quality=self._context(request, soil, weather, [a.applicability for a in sections.all]),
            immediate_actions=sections.immediate, prevention_steps=shown, soil_management=sections.soil, weather_precautions=section,
            monitoring_plan=monitoring, sources=[citation(kb.sources[s], links.get(s, "NOT_CHECKED"))
                                                 for s in dict.fromkeys(i for c in cited for i in c.source_ids)],
            research_candidates=papers, withheld_claims=[WithheldClaim(claim_id=c, reason=r) for c, r in withheld],
            expert_review_required=bool(reasons) or any(a.requires_expert_review for a in sections.all) or "SOURCES_DISAGREE" in codes,
            planner=plan.made_by)
        broken = safety_validator.problems(kb, entry, request, response, weather, self.config.research_mode)
        if broken:
            logger.error("advisory_withheld problems=%s", ",".join(broken))
            return self._refusal(kb, request, "INSUFFICIENT_EVIDENCE", ["SAFETY_CHECK_FAILED"], warnings, soil, tools, now)
        return response

    @staticmethod
    def _context(request: AdvisoryRequest, soil: SoilReport, weather: Optional[WeatherReport], scopes: List[str]) -> ContextReport:
        good = soil_agent.usable(soil)
        return ContextReport(
            weather="MISSING" if weather is None else "PARTIAL" if weather.missing else "GOOD",
            soil="GOOD" if {"ph", "nitrogen", "phosphorus", "potassium"} <= good else "PARTIAL" if any(v.value is not None for v in soil.values) else "MISSING",
            regional_evidence="GOOD" if "GUJARAT" in scopes else "PARTIAL" if scopes else "MISSING",
            missing=[*(f for f in _FARM_FIELDS if getattr(request.farm_context, f) is None), *(f"soil_{v.parameter}" for v in soil.values if v.value is None)])

    @staticmethod
    def _common(kb: KnowledgeBase, request: AdvisoryRequest, soil: SoilReport, tools: _Tools, now: datetime, codes: List[str]) -> Dict[str, Any]:
        p, language = request.prediction, request.preferences.language
        return {"advisory_id": uuid.uuid4().hex, "prediction_id": p.prediction_id, "crop": p.crop, "disease": p.disease, "model_version": p.model_version, "language": language,
                "regional_context": RegionalContext(state=request.farm_context.state, district=request.farm_context.district), "soil": soil,
                "treatment_information": synthesizer.treatment(request.preferences.include_chemical_information, language),
                "warnings": synthesizer.notes([*codes, *(["DRAFT_LANGUAGE"] if language != "en" else [])], language), "tool_steps": tools.steps,
                "knowledge_base_version": kb.index["kb_version"], "engine_version": ENGINE_VERSION, "generated_at": now}

    def _refusal(self, kb: KnowledgeBase, request: AdvisoryRequest, status: str, reasons: List[str], warnings: List[str], soil: SoilReport, tools: _Tools,
                 now: datetime, withheld: Optional[List[Tuple[str, str]]] = None, papers: Optional[List[ResearchCandidate]] = None) -> AdvisoryResponse:
        """No step, no disease name, no source. Only a safe general text."""
        message = next((r for r in ("HEALTHY_CLASS", "STATE_NOT_COVERED") if r in reasons), status)
        common = self._common(kb, request, soil, tools, now, warnings)
        if status in ("NOT_ELIGIBLE", "EXPERT_REVIEW_REQUIRED"):
            common["disease"] = None  # the photo result may not be shown, so it cannot be shown by mistake either
        return AdvisoryResponse(
            **common, status=status, reasons=reasons,
            message=text("status", message, request.preferences.language), context_quality=self._context(request, soil, None, []),
            immediate_actions=[], prevention_steps=[], soil_management=[],
            weather_precautions=WeatherSection(status="NOT_AVAILABLE", reason="NO_STEPS_GIVEN"), monitoring_plan=None, sources=[], research_candidates=papers or [],
            withheld_claims=[WithheldClaim(claim_id=c, reason=r) for c, r in withheld or []], expert_review_required=status != "NOT_ELIGIBLE", planner="RULES")
