Feature: Qualify interchangeable candidate adapters without transferring evidence
  Scenario: One candidate fails quality
    Given one model/runtime/procedure profile has a RED quality result
    When the registry evaluates another candidate
    Then the other candidate remains unqualified until its own exact-bound evidence exists
    And the result is not generalized to every model or CPU inference

  Scenario: Compare candidates under a frozen workload
    Given identical workload, corpus, procedure, rubric and budgets
    And two separately bound candidate profiles
    When their outcomes are compared
    Then the comparison is eligible for scoped descriptive reporting
    And quantization, runtime and resource differences are retained as profile differences
    And no model-weight-only or production-quality claim is inferred

  Scenario: Compare engineering procedures
    Given the same candidate profile, corpus, rubric and budgets
    And two frozen procedure arms
    When their outcomes are compared
    Then model identity is held fixed
    And changed output budgets invalidate this controlled contrast

  Scenario: Route alias differs from runtime name
    Given a profile declares the registered gateway path and request model
    And its expected served model identity
    When the adapter invokes inference
    Then the request follows the qualified gateway mapping
    And the response identity is independently checked
    And an unsupported alias fails closed without changing the runtime

  Scenario: A reset cannot trigger a hidden model retry
    Given one bounded candidate call fails or its cleanup is unknown
    When the worker records the result
    Then the failed attempt is retained
    And no automatic candidate retry occurs
    And uncertain key cleanup stops the study
