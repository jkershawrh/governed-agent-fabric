Feature: Evidence-bound earned authority and inference placement
  Scenario: Qualified procedure earns a bounded grant
    Given independent support observations for an exact procedure and context
    When qualification and current policy allow the requested scope
    Then the procedure receives only the bounded requested grant
    And qualification alone does not execute work

  Scenario: Scope violation does not mutate the target
    Given a grant for registry-a/model-a
    When the procedure requests registry-b/model-b
    Then execution is denied and mutation count is unchanged

  Scenario: Revoked authority cannot execute
    Given a previously active grant
    When authority is withdrawn
    Then subsequent execution is denied

  Scenario: Lost reply does not authorize a second mutation
    Given a durable committed attempt
    When its exact command is retried
    Then the existing attempt is reconciled without another mutation

  Scenario: Inference provider changes do not broaden authority
    Given two approved providers of the same pinned model
    When new inference sessions move to the remaining provider
    Then tenant attribution and model access remain enforced
    And tool permission does not expand

  Scenario: Local evidence cannot certify the cluster pair
    Given a passing local-fixture observation
    When the live-two-cluster rubric is evaluated
    Then the live gate remains AMBER

# Observed on Flightpath only; the two-cluster product gate is not certified.
Scenario: Restrict a private MaaS model to the qualified test identity
  Given the owned pinned Granite provider and one identity-restricted subscription
  When its short-lived MaaS key requests the bounded synthetic completion
  Then inference succeeds through the private TLS gateway
  And missing and invalid keys are denied
  And the bounded rate-limit probe receives a refusal
  When the test-created key is revoked
  Then inference using that key is denied
  And key metadata retains the declared identity, subscription and default tenant

  Scenario: An isolated stronger model uses the same synthetic qualification workload
    Given the six frozen seed-29 synthetic cases and their constructed references
    And the Granite 8B provider runs in folsom-model-eval
    When governed access, subscription isolation and key revocation pass preflight
    Then each case receives one bounded model call with the unchanged prompt and budget
    And exact correctness is graded independently of serving readiness
    And a failed case remains RED without an automatic retry

  Scenario: Conflicting evidence leaves a policy constraint unresolved
    Given two cited DATA records disagree on a required typed fact
    When the registered constraint procedure classifies the evidence
    Then the disputed fact is omitted from supported facts
    And the constraint remains unresolved with both evidence citations
    And classification does not authorize a business action

  Scenario: A provided false flag remains supported evidence
    Given every cited DATA record provides the boolean value false
    When evidence is classified under a registered toy policy
    Then the flag is supported with its original boolean type
    And it is not classified as missing

  Scenario: A quota constraint does not claim runtime capacity
    Given fresh reported namespace usage and a proposed resource increment
    When incremental usage exceeds a declared hard dimension
    Then the quota constraint is violated without attempting admission
    And sufficient quota alone does not establish scheduling or performance

  Scenario: Historical classification cannot grant current permission
    Given an old operational snapshot with passing classification agreement
    When a new decision requires a current exact-scope permission
    Then stale or scope-mismatched evidence remains unresolved
    And no execution authority is granted
