import threading

from brain.tools.tool_registry import ToolRegistry
from brain.tools.calculator_tool import CalculatorTool
from brain.web_intelligence.web_search_tool import WebSearchTool
from brain.image_search.image_search_tool import ImageSearchTool
from brain.tier.capability_resolver import CapabilityResolver
from brain.tier.default_models import create_default_model_registry
from brain.tier.model_router import ModelRouter
from brain.language.language_pipeline import LanguagePipeline
from brain.tools.tool_executor import ToolExecutor
from brain.tier.entitlement.service import TierEntitlementService
from brain.tier.entitlement.validator import TierEntitlementValidator
from brain.tools.tool_pipeline import ToolPipeline
from brain.tools.tool_trigger_analyzer import ToolTriggerAnalyzer

# --- NEW (bucket B) ---
from brain.recharge.config import DEV_BRAIN_RECHARGE_CONFIG
from brain.recharge.calculator import (
    BrainUnitCalculator,
    CostBasedBrainUnitPolicy,
)
from brain.recharge.cost.cost_resolver import ExecutionCostResolver
from brain.recharge.cost.deepseek_cost_source import DeepSeekCostSource
from brain.recharge.cost.openai_cost_source import OpenAICostSource
from brain.recharge.cost.claude_cost_source import ClaudeCostSource
from brain.llm.llm_telemetry_signal_evaluator import (
    LLMTelemetrySignalEvaluator,
)
from brain.self_development.observation.signal_detector import SignalDetector
from brain.self_development.improvement.improvement_manager import (
    ImprovementManager,
)
from brain.self_development.observation.observation_coordinator import (
    ObservationCoordinator,
)
from brain.vision.config import VisionSettings
from brain.vision.factory import VisionProviderFactory
from brain.attachments.understanding_pipeline import (
    AttachmentUnderstandingPipeline,
)


class BrainRuntime:
    """
    Application-lifetime shared infrastructure for IRABrain.

    Built once at startup. Must NEVER hold a DB session, a user,
    or any per-request state.
    """

    _default = None
    _default_lock = threading.Lock()

    @classmethod
    def get_default(cls) -> "BrainRuntime":
        """Lazy singleton for scripts and tests. The app should still
        create one runtime at startup and pass it explicitly."""
        if cls._default is None:
            with cls._default_lock:
                if cls._default is None:
                    cls._default = cls()
        return cls._default

    def __init__(self):
        print("[BRAIN RUNTIME] Initializing shared infrastructure...")

        # ---------- tools ----------
        self.tool_trigger_analyzer = ToolTriggerAnalyzer()
        self.tool_registry = ToolRegistry()
        self.tool_registry.register(CalculatorTool())
        self.tool_registry.register(WebSearchTool())
        self.tool_registry.register(ImageSearchTool())
        self.tool_executor = ToolExecutor(self.tool_registry)
        self.tool_pipeline = ToolPipeline(
            registry=self.tool_registry,
            executor=self.tool_executor,
        )

        # ---------- tier / models / language ----------
        self.capability_resolver = CapabilityResolver()
        self.model_registry = create_default_model_registry()
        self.model_router = ModelRouter(self.model_registry)
        self.language_pipeline = LanguagePipeline()
        self.tier_entitlement_service = TierEntitlementService()
        self.tier_entitlement_validator = TierEntitlementValidator()

        # ---------- billing config (pure config + math) ----------
        self.recharge_config = DEV_BRAIN_RECHARGE_CONFIG
        self.cost_resolver = self._build_cost_resolver(self.recharge_config)
        self.brain_unit_calculator = BrainUnitCalculator(
            policy=CostBasedBrainUnitPolicy(
                unit_cost=self.recharge_config.brain_units.unit_cost,
                version=self.recharge_config.brain_units.version,
                target_currency=self.recharge_config.brain_units.currency,
                usd_to_inr_rate=self.recharge_config.brain_units.usd_to_inr_rate,
            )
        )

        # ---------- self-development observation ----------
        self.telemetry_evaluator = LLMTelemetrySignalEvaluator()
        self.signal_detector = SignalDetector()
        self.improvement_manager = ImprovementManager()
        self.observation_coordinator = ObservationCoordinator(
            signal_detector=self.signal_detector,
            improvement_manager=self.improvement_manager,
        )

        # ---------- vision (thread pool + cache must live once) ----------
        vision_settings = VisionSettings.from_env()
        self.vision_settings = vision_settings
        self.attachment_understanding = AttachmentUnderstandingPipeline(
            vision_service=VisionProviderFactory.create_service(vision_settings),
            max_images=vision_settings.max_images_per_message,
        )

        print("[BRAIN RUNTIME] Shared infrastructure initialized.")

    @staticmethod
    def _build_cost_resolver(cfg) -> ExecutionCostResolver:
        sources = [
            DeepSeekCostSource(
                input_cost_per_million=cfg.deepseek.input_cost_per_million,
                output_cost_per_million=cfg.deepseek.output_cost_per_million,
                cached_input_cost_per_million=cfg.deepseek.cached_input_cost_per_million,
                version=cfg.deepseek.version,
            ),
        ]
        if cfg.openai is not None:
            sources.append(
                OpenAICostSource(
                    model_pricing=cfg.openai.models,
                    version=cfg.openai.version,
                )
            )
        if cfg.claude is not None:
            sources.append(
                ClaudeCostSource(
                    model_pricing=cfg.claude.models,
                    version=cfg.claude.version,
                )
            )
        if getattr(cfg, "gemini_text", None) is not None:
            from brain.recharge.cost.gemini_image_cost_source import (
                GeminiTextCostSource,
            )
            sources.append(
                GeminiTextCostSource(
                    model_pricing=cfg.gemini_text.models,
                    version=cfg.gemini_text.version,
                )
            )
        return ExecutionCostResolver(sources=sources)