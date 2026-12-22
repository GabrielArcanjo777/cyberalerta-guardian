from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping
from uuid import uuid4

from app.channel_adapters import (
    ChannelIngressService,
    DeliveryStatus,
    InMemoryDeliveryStatusRegistry,
    InMemoryProviderMessageRegistry,
    OutboundMessage,
    OutboundMessageKind,
)
from app.channel_adapters.evolution_demo_adapter import (
    EvolutionDemoAdapter,
    EvolutionDemoConfig,
    EvolutionDemoIgnoredEvent,
    EvolutionDemoPayloadError,
)
from app.consent import ConsentService
from app.dual_bot.messages import responsible_alert_for
from app.event_model import AuditLog, BotEventType, EventModelService
from app.event_model.models import RiskLevel
from app.hybrid.events import emit_hybrid_events
from app.hybrid.models import HybridAction
from app.hybrid.service import HybridAnalysisService, build_hybrid_service_from_config
from app.evolution_demo.models import (
    EvolutionDemoHealthResponse,
    EvolutionDemoOutboundRecord,
    EvolutionDemoWebhookResponse,
)


def mask_evolution_address(value: str | None) -> str:
    if not value:
        return ""
    stripped = value.removeprefix("whatsapp:")
    if "@" in stripped:
        stripped = stripped.split("@", 1)[0]
    if len(stripped) <= 4:
        return "*" * len(stripped)
    return f"{'*' * max(len(stripped) - 4, 0)}{stripped[-4:]}"


class EvolutionDemoService:
    def __init__(
        self,
        *,
        adapter: EvolutionDemoAdapter | None = None,
        event_model: EventModelService | None = None,
        guardian_address: str | None = None,
        hybrid_service: HybridAnalysisService | None = None,
        consent_service: ConsentService | None = None,
    ) -> None:
        self.event_model = event_model or EventModelService.in_memory()
        self.consent_service = consent_service or ConsentService(self.event_model.event_bus)
        self.adapter = adapter or EvolutionDemoAdapter()
        self.config: EvolutionDemoConfig = self.adapter.config
        self.guardian_address = (
            guardian_address if guardian_address is not None else self.config.guardian_address
        )
        self.provider_messages = InMemoryProviderMessageRegistry()
        self.delivery_statuses = InMemoryDeliveryStatusRegistry()
        self.ingress = ChannelIngressService(
            event_model=self.event_model,
            provider_message_registry=self.provider_messages,
        )
        self._delivery_record_count = 0
        # Hybrid pipeline. Built from AppConfig by default (disabled + shadow),
        # so this never changes behavior until explicitly enabled.
        if hybrid_service is None:
            from app.core.config import config as _config

            hybrid_service = build_hybrid_service_from_config(_config)
        self.hybrid_service = hybrid_service

    def health(self) -> EvolutionDemoHealthResponse:
        return EvolutionDemoHealthResponse(
            provider=self.adapter.provider.value,
            mode="live_unofficial",
            production=False,
            api_url_configured=bool(self.config.api_url),
            api_key_configured=bool(self.config.api_key),
            instance_name_configured=bool(self.config.instance_name),
            guardian_address_configured=bool(self.guardian_address),
            network_send_ready=self.config.can_send,
            delivery_records=self._delivery_record_count,
        )

    def handle_webhook(
        self,
        payload: Mapping[str, Any],
        *,
        guardian_alias: str | None = None,
        guardian_address: str | None = None,
    ) -> EvolutionDemoWebhookResponse:
        before_events = len(self.event_model.repositories.events.list_all())
        try:
            inbound = self.adapter.parseProviderPayload(payload)
        except EvolutionDemoIgnoredEvent as exc:
            return self._ignored_response(str(exc))
        except EvolutionDemoPayloadError:
            raise

        consent = self.consent_service.active_record()
        if consent is None:
            self._audit_ignored_without_consent(inbound.provider.value)
            return self._ignored_response("Sem consentimento ativo: mensagem descartada sem analise.")

        # O apelido vem do cadastro do consentimento. O pushName e escrito por quem
        # mandou a mensagem e nao pode chegar ao caso nem ao texto do alerta.
        protected_person_alias = consent.protected_person_alias
        ingress_result = self.ingress.ingest_normalized(
            inbound=inbound.model_copy(
                update={"protected_person_id": consent.protected_person_id, "profile_name": None}
            ),
            protected_person_alias=protected_person_alias,
            guardian_alias=guardian_alias or consent.guardian_alias or "Contato de confianca",
        )

        outbound_messages: list[EvolutionDemoOutboundRecord] = []
        assessment = None
        case = None
        if ingress_result.risk_assessment_id:
            assessment = self.event_model.repositories.risk_assessments.get(
                ingress_result.risk_assessment_id
            )
        if ingress_result.case_id:
            case = self.event_model.repositories.cases.get(ingress_result.case_id)

        # --- Hybrid detection pipeline (deterministic + LLM + Policy Engine) ---
        # Runs on every non-duplicate message with an assessment. In the default
        # posture (LLM disabled OR shadow mode) it only records events/decisions
        # and never changes the alerting behavior below.
        hybrid_should_alert = False
        if not ingress_result.duplicate and assessment is not None:
            hybrid_outcome = self.hybrid_service.analyze(
                assessment=assessment,
                message_text=inbound.body,
                sender_is_new_number="new_number" in assessment.signals,
            )
            emit_hybrid_events(
                self.event_model.event_bus,
                hybrid_outcome,
                message_id=ingress_result.message_id,
                case_id=ingress_result.case_id,
                protected_person_id=case.protected_person_id if case else None,
            )
            ctx = self.hybrid_service.context
            hybrid_active = ctx.llm_enabled and not ctx.shadow_mode
            if hybrid_active:
                hybrid_should_alert = (
                    hybrid_outcome.decision.action == HybridAction.AUTO_ALERT
                    and not hybrid_outcome.decision.shadow_decision
                )

        # Whether to alert the trusted contact. When the hybrid pipeline is live
        # (enabled + not shadow) the Policy Engine's AUTO_ALERT governs; otherwise
        # the existing deterministic rule (case + HIGH risk) governs — unchanged.
        ctx = self.hybrid_service.context
        hybrid_active = ctx.llm_enabled and not ctx.shadow_mode
        if hybrid_active:
            should_alert = hybrid_should_alert and case is not None
        else:
            should_alert = (
                case is not None
                and assessment is not None
                and assessment.risk_level == RiskLevel.HIGH
            )

        # By design the bot NEVER messages the person who sent the inbound text
        # (that would spam every contact of a paired number). The analysis result
        # only goes to (1) the single configured trusted contact and (2) the
        # backend event model / Guardian Console. This holds in production too.
        if not ingress_result.duplicate and should_alert and case is not None and assessment is not None:
            destination = guardian_address or self.guardian_address
            alert_body = responsible_alert_for(
                protected_person_alias=protected_person_alias,
                risk_level=assessment.risk_level.value,
                signals=assessment.signals,
                case_id=case.case_id,
                language="pt",
            )
            if destination:
                outbound_messages.append(
                    self._send_guardian_alert(
                        to_address=destination,
                        body=alert_body,
                        message_id=ingress_result.message_id,
                        case_id=case.case_id,
                        protected_person_id=case.protected_person_id,
                    )
                )
            else:
                outbound_messages.append(
                    self._simulate_guardian_alert(
                        case_id=case.case_id,
                        protected_person_id=case.protected_person_id,
                    )
                )

        events = self.event_model.repositories.events.list_all()[before_events:]
        risk_score = assessment.score if assessment else None
        risk_level = assessment.risk_level.value if assessment else None
        return EvolutionDemoWebhookResponse(
            provider=self.adapter.provider.value,
            accepted=True,
            duplicate=ingress_result.duplicate,
            provider_message_id=inbound.external_message_id,
            message_id=ingress_result.message_id,
            risk_assessment_id=ingress_result.risk_assessment_id,
            risk_score=risk_score,
            risk_level=risk_level,
            case_id=ingress_result.case_id,
            case_created=ingress_result.case_id is not None,
            guardian_notified=any(
                message.kind == OutboundMessageKind.GUARDIAN_ALERT.value
                and message.status != DeliveryStatus.FAILED.value
                for message in outbound_messages
            ),
            outbound_messages=outbound_messages,
            events=[event.event_type.value for event in events],
        )

    def _audit_ignored_without_consent(self, provider: str) -> None:
        """Registra so que houve um descarte: sem texto, numero ou nome do remetente."""
        self.event_model.repositories.audit_logs.save(
            AuditLog(
                actor="channel_adapter",
                action="ChannelInboundIgnoredWithoutConsent",
                target_type="channel_message",
                target_id="not_stored",
                payload={"provider": provider},
            )
        )

    def _ignored_response(self, message: str) -> EvolutionDemoWebhookResponse:
        return EvolutionDemoWebhookResponse(
            provider=self.adapter.provider.value,
            accepted=True,
            ignored=True,
            duplicate=False,
            case_created=False,
            guardian_notified=False,
            events=[],
            demo_notice=f"{message} Evolution is an unofficial WhatsApp Web channel (portfolio, not production).",
        )

    def _send_guardian_alert(
        self,
        *,
        to_address: str,
        body: str,
        message_id: str | None,
        case_id: str,
        protected_person_id: str,
    ) -> EvolutionDemoOutboundRecord:
        result = self.adapter.sendMessage(
            OutboundMessage(
                provider=self.adapter.provider,
                to=to_address,
                body=body,
                templateName="guardian_alert",
                metadata={
                    "kind": OutboundMessageKind.GUARDIAN_ALERT.value,
                    "related_message_id": message_id,
                    "demo": True,
                },
                caseId=case_id,
                protectedPersonId=protected_person_id,
            )
        )
        record = self._record_outbound(
            result,
            kind=OutboundMessageKind.GUARDIAN_ALERT.value,
            case_id=case_id,
        )
        if result.status != DeliveryStatus.FAILED:
            self._publish_responsible_notified(
                case_id=case_id,
                protected_person_id=protected_person_id,
                provider_message_id=result.provider_message_id,
                status=result.status.value,
                to_address=to_address,
                simulated=result.simulated,
            )
        return record

    def _simulate_guardian_alert(
        self,
        *,
        case_id: str,
        protected_person_id: str,
    ) -> EvolutionDemoOutboundRecord:
        provider_message_id = f"evolution-demo-simulated-guardian-{uuid4().hex}"
        self._publish_responsible_notified(
            case_id=case_id,
            protected_person_id=protected_person_id,
            provider_message_id=provider_message_id,
            status=DeliveryStatus.DELIVERED.value,
            to_address="simulated_guardian",
            simulated=True,
        )
        return EvolutionDemoOutboundRecord(
            provider_message_id=provider_message_id,
            to_address_masked="simulated_guardian",
            kind=OutboundMessageKind.GUARDIAN_ALERT.value,
            status=DeliveryStatus.DELIVERED.value,
            retryable=False,
            simulated=True,
            related_case_id=case_id,
        )

    def _record_outbound(
        self,
        result,
        *,
        kind: str,
        case_id: str | None,
    ) -> EvolutionDemoOutboundRecord:
        self.delivery_statuses.record_outbound(result, updated_at=datetime.now(timezone.utc))
        self._delivery_record_count += 1
        self.event_model.event_bus.publish_type(
            BotEventType.DELIVERY_STATUS_UPDATED,
            aggregate_type="outbound_message",
            aggregate_id=result.provider_message_id,
            source="channel_adapter",
            case_id=case_id,
            payload={
                "provider": result.provider.value,
                "provider_message_id": result.provider_message_id,
                "status": result.status.value,
                "retryable": result.retryable,
                "to_masked": mask_evolution_address(result.to_address),
                "kind": kind,
                "demo": True,
                "simulated": result.simulated,
            },
        )
        return EvolutionDemoOutboundRecord(
            provider_message_id=result.provider_message_id,
            to_address_masked=mask_evolution_address(result.to_address),
            kind=kind,
            status=result.status.value,
            retryable=result.retryable,
            simulated=result.simulated,
            related_case_id=case_id,
        )

    def _publish_responsible_notified(
        self,
        *,
        case_id: str,
        protected_person_id: str,
        provider_message_id: str,
        status: str,
        to_address: str,
        simulated: bool,
    ) -> None:
        self.event_model.event_bus.publish_type(
            BotEventType.RESPONSIBLE_NOTIFIED,
            aggregate_type="case",
            aggregate_id=case_id,
            source="channel_adapter",
            case_id=case_id,
            protected_person_id=protected_person_id,
            payload={
                "provider": self.adapter.provider.value,
                "provider_message_id": provider_message_id,
                "status": status,
                "to_masked": mask_evolution_address(to_address),
                "demo": True,
                "simulated": simulated,
            },
        )
