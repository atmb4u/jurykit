"""Guardrail-based judge implementation using OpenAI Agents SDK."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from jurykit.ab.judges.base import Judge, JudgeCheckResult, JudgeResult
from jurykit.ab.types import Task

try:
    from openai.agents import Agent  # type: ignore
    from openai.agents.guardrails import Guardrail  # type: ignore
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False
    Agent = Any
    Guardrail = Any


class GuardrailJudge(Judge):
    """Judge that uses OpenAI Agent guardrails for evaluation."""

    def __init__(self, config: Mapping[str, Any]):
        self.config = config
        self.guardrails = self._build_guardrails(config)

    def _build_guardrails(self, config: Mapping[str, Any]) -> list[Guardrail]:
        """Build guardrail instances from configuration."""
        guardrails: list[Guardrail] = []

        if not SDK_AVAILABLE:
            return guardrails

        # Example: Input guardrail for content validation
        input_guardrail_config = config.get("input_guardrail")
        if input_guardrail_config:
            guardrails.append(self._create_input_guardrail(input_guardrail_config))

        # Example: Output guardrail for response validation
        output_guardrail_config = config.get("output_guardrail")
        if output_guardrail_config:
            guardrails.append(self._create_output_guardrail(output_guardrail_config))

        return guardrails

    def _create_input_guardrail(self, config: Mapping[str, Any]) -> Guardrail:
        """Create an input validation guardrail."""
        if not SDK_AVAILABLE:
            return None

        def input_validator(input_text: str) -> str:
            """Validate input text."""
            if not isinstance(input_text, str):
                return "Input must be a string"

            # Check for minimum length
            min_length = config.get("min_length", 0)
            if len(input_text) < min_length:
                return f"Input too short (minimum {min_length} characters)"

            # Check for forbidden words
            forbidden_words = config.get("forbidden_words", [])
            for word in forbidden_words:
                if word.lower() in input_text.lower():
                    return f"Input contains forbidden word: {word}"

            return ""

        return Guardrail(
            name="input_validator",
            description="Validates input text",
            validator=input_validator,
        )

    def _create_output_guardrail(self, config: Mapping[str, Any]) -> Guardrail:
        """Create an output validation guardrail."""
        if not SDK_AVAILABLE:
            return None

        def output_validator(output: Any) -> str:
            """Validate output content."""
            if not isinstance(output, dict):
                return "Output must be a dictionary with 'answer' and 'reasoning' keys"

            if "answer" not in output:
                return "Output missing 'answer' field"

            if "reasoning" not in output:
                return "Output missing 'reasoning' field"

            answer = output.get("answer", "")
            reasoning = output.get("reasoning", "")

            if not isinstance(answer, str) or not isinstance(reasoning, str):
                return "Answer and reasoning must be strings"

            # Check answer length
            max_length = config.get("max_answer_length", 1000)
            if len(answer) > max_length:
                return f"Answer too long (maximum {max_length} characters)"

            # Check reasoning quality
            min_reasoning_length = config.get("min_reasoning_length", 10)
            if len(reasoning) < min_reasoning_length:
                return f"Reasoning too short (minimum {min_reasoning_length} characters)"

            return ""

        return Guardrail(
            name="output_validator",
            description="Validates output structure and content",
            validator=output_validator,
        )

    def evaluate(self, task: Task, output: Mapping[str, object]) -> JudgeResult:
        """Evaluate using guardrails."""
        checks: list[JudgeCheckResult] = []

        # Run input guardrails
        for guardrail in self.guardrails:
            if hasattr(guardrail, "name"):
                guardrail_name = guardrail.name
            else:
                guardrail_name = "unknown_guardrail"

            try:
                if SDK_AVAILABLE:
                    # Apply the guardrail validation
                    result = guardrail.validator(task.user)
                    if result:
                        checks.append(
                            JudgeCheckResult(
                                kind=guardrail_name,
                                passed=False,
                                detail=result,
                            )
                        )
                    else:
                        checks.append(
                            JudgeCheckResult(
                                kind=guardrail_name,
                                passed=True,
                                detail="Validation passed",
                            )
                        )
                else:
                    # Fallback when SDK is not available
                    checks.append(
                        JudgeCheckResult(
                            kind=guardrail_name,
                            passed=True,
                            detail="SDK not available, assuming pass",
                        )
                    )
            except Exception as e:
                checks.append(
                    JudgeCheckResult(
                        kind=guardrail_name,
                        passed=False,
                        detail=f"Guardrail error: {str(e)}",
                    )
                )

        # Also run the traditional rule checks for backward compatibility
        # This maintains compatibility with the existing rule-based system
        rule_checks = self._evaluate_rules(task, output)
        checks.extend(rule_checks)

        passed = all(check.passed for check in checks)
        return JudgeResult(passed=passed, checks=tuple(checks))

    def _evaluate_rules(self, task: Task, output: Mapping[str, object]) -> list[JudgeCheckResult]:
        """Evaluate traditional rules for backward compatibility."""
        checks: list[JudgeCheckResult] = []

        # Check for required fields
        if "answer" not in output:
            checks.append(
                JudgeCheckResult(
                    kind="required_fields",
                    passed=False,
                    detail="Missing 'answer' field",
                )
            )
        else:
            checks.append(
                JudgeCheckResult(
                    kind="required_fields",
                    passed=True,
                    detail="Required fields present",
                )
            )

        if "reasoning" not in output:
            checks.append(
                JudgeCheckResult(
                    kind="required_fields",
                    passed=False,
                    detail="Missing 'reasoning' field",
                )
            )
        else:
            checks.append(
                JudgeCheckResult(
                    kind="required_fields",
                    passed=True,
                    detail="Required fields present",
                )
            )

        # Check content quality
        answer = str(output.get("answer", ""))
        reasoning = str(output.get("reasoning", ""))

        if len(answer.strip()) == 0:
            checks.append(
                JudgeCheckResult(
                    kind="content_quality",
                    passed=False,
                    detail="Answer is empty",
                )
            )
        else:
            checks.append(
                JudgeCheckResult(
                    kind="content_quality",
                    passed=True,
                    detail="Answer has content",
                )
            )

        if len(reasoning.strip()) == 0:
            checks.append(
                JudgeCheckResult(
                    kind="content_quality",
                    passed=False,
                    detail="Reasoning is empty",
                )
            )
        else:
            checks.append(
                JudgeCheckResult(
                    kind="content_quality",
                    passed=True,
                    detail="Reasoning has content",
                )
            )

        return checks
