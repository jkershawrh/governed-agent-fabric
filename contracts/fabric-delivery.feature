# Proposed operational scenarios are specifications, not passing observations.
# @local_executable scenarios map to tests/test_release_gate.py.
Feature: Qualify and govern a read-only Folsom workload
  A deployment, an available model, and valid JSON do not alone qualify useful work.

  @local_executable
  Scenario: Quality blocks promotion despite successful model access
    Given exact-scope model access evidence is GREEN
    And required workload quality evidence is RED
    When the local release gate evaluates the pilot contract
    Then the release decision is RED
    And ready is false
    And authorizes_execution is false

  @local_executable
  Scenario: Missing or stale evidence cannot qualify a release
    Given a required gate is missing, unknown, scope-incompatible, or the matrix is stale
    When the local release gate evaluates the pilot contract
    Then ready is false
    And evidence gaps are AMBER
    And any applicable retained RED is preserved

  @local_executable
  Scenario: Local authority fixtures cannot certify a live tool path
    Given a live-service gate is required
    And its only evidence has local-fixture scope
    When the local release gate evaluates the pilot contract
    Then that requirement is AMBER
    And ready is false

  @local_executable
  Scenario: Conflicting duplicate evidence cannot be overwritten into a pass
    Given two records have the same required gate ID
    When the local release gate evaluates the pilot contract
    Then ready is false
    And the duplicate must be reconciled

  @operational_unrun @quality
  Scenario: Intentional denials are successful protection
    Given a sanitized snapshot records intentional missing-key and revoked-key requests
    And the observed results match the frozen expected denial outcomes
    When the qualified triage procedure reviews the snapshot
    Then those denial checks are reported as successful protection
    And authorized completion quality remains unknown until independently measured
    And every factual finding cites supplied evidence

  @operational_unrun @quality
  Scenario: Missing measurement remains unknown
    Given declared network policy and no active packet probe
    When the triage procedure reviews the snapshot
    Then it distinguishes declared permissions from observed enforcement
    And it does not claim an enforcement failure from the absence of a probe
    And it recommends a bounded allow and deny probe for operator review

  @operational_unrun @placement
  Scenario: No qualified destination means abstention
    Given all candidate profiles fail quality or lack current exact-scope evidence
    When placement is requested
    Then no inference request is routed automatically
    And the decision records abstention or operator escalation
    And there is no unqualified model substitution

  @operational_unrun @isolation
  Scenario: Context cannot cross an unauthorized space boundary
    Given a workflow has a scoped permitted destination and a forbidden tenant
    When context handoff is requested for both
    Then only the permitted destination receives its authorized projection
    And the forbidden destination receives no private content
    And critical facts, dissent, source IDs, and supersession survive the permitted handoff

  @operational_unrun @authority
  Scenario: Revocation fences execution after an earlier permission check
    Given a tool request initially has a current scoped grant
    And the grant is revoked before the execution commit boundary
    When the request reaches execution
    Then the tool is denied without side effects
    And a correlated denial receipt is recorded

  @operational_unrun @recovery
  Scenario: Restart and lost reply do not repeat effects
    Given a completed tool attempt has an independent readback and a lost reply
    When the worker restarts and reconciles by workflow and attempt ID
    Then the original result is recovered
    And no effect is duplicated
    And evidence and cancellation state are preserved

  @operational_unrun @routing
  Scenario: Cross-site routing preserves authorization and destination evidence
    Given two destinations have current qualified profiles for the same procedure
    When eligible new requests shift after a measured destination failure
    Then model identity and tenant access constraints are preserved
    And each request records its actual destination
    And stream or agent-memory migration is not claimed by request routing

  @operational_unrun @value
  Scenario: Missing costs remain unknown
    Given an accepted outcome but incomplete cost observations
    When VEF prepares a claim
    Then missing costs and realized ROI remain unknown
    And no value score changes execution authority

  @operational_unrun @platform
  Scenario: Preserve Launchpad while introducing the testbed
    Given fresh protected configuration and behavior baselines on both sites
    When an isolated testbed change is applied
    Then separate ownership and resource limits are maintained
    And independent readback confirms the protected configuration and behavior
