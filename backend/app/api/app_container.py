"""Composition root: builds the long-lived collaborators once per application."""

from datetime import timedelta
from zoneinfo import ZoneInfo

from app.ai.ai_client_factory import AiClientFactory
from app.ai.checklist_extractor import ChecklistExtractor
from app.ai.client_format_detector import ClientFormatDetector
from app.ai.closing_date_extractor import ClosingDateExtractor
from app.ai.datasheet_parameter_extractor import DatasheetParameterExtractor
from app.ai.datasheet_reader import DatasheetReader
from app.ai.delivery_scope_detector import DeliveryScopeDetector
from app.ai.document_text_extractor import DocumentTextExtractor
from app.ai.entity_extractor import EntityExtractor
from app.ai.evidence_matcher import EvidenceMatcher
from app.ai.passage_splitter import PassageSplitter
from app.ai.requirement_extractor import RequirementExtractor
from app.ai.reranker import Reranker
from app.ai.rfp_analysis_pipeline import RfpAnalysisPipeline
from app.ai.section_classifier import SectionClassifier
from app.ai.section_splitter import SectionSplitter
from app.ai.spacy_pipeline_factory import SpacyPipelineFactory
from app.core.clock import Clock
from app.core.local_time import LocalTime
from app.core.settings import Settings
from app.domain.constraint_parser import ConstraintParser
from app.domain.evidence_thresholds import EvidenceThresholds
from app.domain.rating_policy import RatingPolicy
from app.domain.task_due_date_policy import TaskDueDatePolicy
from app.domain.token_budget import TokenBudget
from app.infrastructure.database import Database
from app.infrastructure.document_exporter import DocumentExporter
from app.infrastructure.file_vault import FileVault
from app.infrastructure.malware_scanner import MalwareScanner
from app.infrastructure.notification_service import NotificationService
from app.infrastructure.rule_config import RuleConfig
from app.infrastructure.vector_store import VectorStore
from app.security.access_policy import AccessPolicy
from app.security.file_signature import FileSignature
from app.security.jwt_service import JwtService
from app.security.password_hasher import PasswordHasher
from app.security.rate_limiter import RateLimiter
from app.security.token_type import TokenType
from app.security.upload_validator import UploadValidator
from app.services.task_deadline_check import TaskDeadlineCheck

_MIN_JWT_SECRET_LENGTH = 32


class AppContainer:
    """Creates and holds the long-lived infrastructure, security and AI adapters.

    Application services are cheap and request-scoped, so FastAPI dependencies
    build them per request from these adapters (tests replace adapters with fakes).

    Collaborators are passed through constructors (CLAUDE.md section 3); this
    object is created by `create_app` and stored on `app.state`, not as a global.
    """

    def __init__(self, settings: Settings) -> None:
        """Build the adapters from the settings; refuse a weak JWT signing key (SEC-6)."""
        secret = settings.jwt_secret.get_secret_value()
        if len(secret) < _MIN_JWT_SECRET_LENGTH:
            raise ValueError("PROPBOT_JWT_SECRET must be set to at least 32 random characters.")
        self.settings = settings
        self.clock = Clock()
        self.database = Database(settings.database_url)
        self.vector_store = VectorStore(settings.chroma_host, settings.chroma_port)
        self.file_vault = FileVault(settings.vault_root)
        self.notifications = NotificationService(settings)
        self.token_budget = TokenBudget(
            settings.ai_monthly_token_budget, settings.ai_budget_warning_ratio, ZoneInfo(settings.local_timezone)
        )
        self.malware_scanner = MalwareScanner(
            settings.clamav_host, settings.clamav_port, settings.clamav_timeout_seconds
        )
        self.upload_validator = UploadValidator(settings.max_upload_mb, self.malware_scanner, FileSignature())
        self.password_hasher = PasswordHasher(settings.bcrypt_rounds)
        self.jwt_service = JwtService(secret, settings.jwt_algorithm, self._token_lifetimes(settings), self.clock)
        self.access_policy = AccessPolicy()
        self.auth_rate_limiter = RateLimiter(settings.auth_rate_limit_per_minute)
        ai_clients = AiClientFactory(settings)
        self.llm_client = ai_clients.llm_client()
        self.embedding_client = ai_clients.embedding_client()
        self._rules = RuleConfig(settings.config_dir)
        self.unit_table = self._rules.unit_table()
        self.constraint_parser = ConstraintParser(self.unit_table, self._rules.constraint_rules())
        spacy_factory = SpacyPipelineFactory(self._rules.entity_patterns())
        self.checklist_rules = self._rules.checklist_rules()
        self.ai_rate_limiter = RateLimiter(settings.ai_rate_limit_per_minute)
        classifier = SectionClassifier(
            settings.classifier_model,
            self._rules.section_labels(),
            settings.model_cache_dir,
            settings.classifier_batch_size,
            settings.classifier_max_tokens,
            settings.classifier_input_chars,
        )
        # Models are loaded on first use, so building the pipeline here is cheap.
        self.entity_extractor = EntityExtractor(lambda: spacy_factory.load(settings.spacy_model), self.unit_table)
        self.section_classifier = classifier
        self.rfp_pipeline = self.build_rfp_pipeline(classifier, self.entity_extractor)
        datasheet_reader = DatasheetReader()
        self.datasheet_reader = datasheet_reader
        self.datasheet_extractor = DatasheetParameterExtractor(datasheet_reader, self.unit_table)
        self.passage_splitter = PassageSplitter(settings.passage_chunk_chars, settings.passage_chunk_overlap)
        reranker = Reranker(settings.reranker_model, settings.model_cache_dir, settings.reranker_batch_size)
        self.evidence_matcher = EvidenceMatcher(self.embedding_client, reranker, settings.retrieval_top_k)
        self.rating_policy = RatingPolicy(
            settings.pc_tolerance,
            EvidenceThresholds(
                settings.descriptive_fc_threshold, settings.descriptive_pc_threshold, settings.needs_review_threshold
            ),
        )
        self.document_exporter = DocumentExporter()
        self.local_time = LocalTime(settings.local_timezone)
        self.task_due_date_policy = TaskDueDatePolicy(settings.task_checklist_item_offset_days)
        self.task_deadline_check = TaskDeadlineCheck(
            self.database, self.clock, timedelta(days=settings.task_deadline_alert_days)
        )

    def build_checklist_extractor(self) -> ChecklistExtractor:
        """The checklist extractor over the current LLM client and spaCy wrapper (FR-2.1, D11)."""
        return ChecklistExtractor(
            self.llm_client,
            self.entity_extractor,
            self.checklist_rules,
            self.settings.checklist_chunk_chars,
            self.settings.checklist_parallel_calls,
        )

    def build_rfp_pipeline(
        self, classifier: SectionClassifier, entity_extractor: EntityExtractor
    ) -> RfpAnalysisPipeline:
        """Assemble the RFP pipeline from the rule files, a classifier and the spaCy wrapper (tests pass fakes)."""
        settings = self.settings
        return RfpAnalysisPipeline(
            DocumentTextExtractor(),
            ClientFormatDetector(self._rules.client_formats()),
            SectionSplitter(self._rules.heading_rules()),
            classifier,
            entity_extractor,
            DeliveryScopeDetector(self._rules.scope_cues(), entity_extractor),
            RequirementExtractor(
                entity_extractor,
                self._rules.requirement_modal_phrases(),
                self._rules.requirement_categories(),
                settings.requirement_min_words,
            ),
            ClosingDateExtractor(
                entity_extractor,
                self._rules.closing_date_rules(),
                settings.closing_date_dayfirst,
                settings.local_timezone,
            ),
        )

    @staticmethod
    def _token_lifetimes(settings: Settings) -> dict[TokenType, timedelta]:
        return {
            TokenType.ACCESS: timedelta(hours=settings.access_token_hours),
            TokenType.INVITATION: timedelta(hours=settings.invitation_token_hours),
            TokenType.RESET: timedelta(minutes=settings.reset_token_minutes),
        }
