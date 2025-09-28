from jurykit.ab.metrics import EpisodeMetrics, aggregate


def test_metrics_aggregate_basic() -> None:
    episodes = [
        EpisodeMetrics(
            success=True,
            tool_calls=2,
            tool_errors=0,
            steps=5,
            latency_ms=1500.0,
            prompt_tokens=100,
            completion_tokens=40,
            parse_error=False,
            guardrail_block=False,
        ),
        EpisodeMetrics(
            success=False,
            tool_calls=1,
            tool_errors=1,
            steps=4,
            latency_ms=2100.0,
            prompt_tokens=90,
            completion_tokens=30,
            parse_error=True,
            guardrail_block=False,
        ),
    ]

    metrics = aggregate(episodes)

    assert metrics.success_rate == 0.5
    assert metrics.tokens_total == (140 + 120)
    assert metrics.tool_success_rate == 0.5
    assert metrics.parse_error_rate == 0.5
