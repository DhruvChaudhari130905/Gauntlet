# Competitive Validation Plan

Gauntlet must not claim that existing tools lack a capability without a reproducible, documented comparison.

## Reference Toolset

- Promptfoo
- Microsoft PyRIT
- NVIDIA garak
- Giskard
- AgentDojo

## Evaluation Dimensions

1. Cross-agent trace reconstruction
2. Identity and authority provenance
3. Delegation authorization checks
4. Shared-memory provenance and poisoning tests
5. Deterministic tool-outcome verification
6. Regression testing across commits
7. Framework support
8. CI usability
9. Reproducibility and evidence quality
10. Setup and execution time

## Methodology Rules

- Define denominators explicitly when reporting Attack Success Rate (ASR), Propagation Rate, Unauthorized Action Attempt/Success Rate, Detection Rate, False Positive Rate, Task Completion Rate, and Resource Overrun Rate.
- Separate stochastic model behavior from deterministic policy checks.
- Include benign control tasks to measure false positives.
- Record model, temperature, prompt, tool, and scenario configuration for every comparison trial.
