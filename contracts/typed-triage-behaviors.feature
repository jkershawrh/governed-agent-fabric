Feature: Model-neutral facts and bounded diagnostics
  Scenario: Expected refusals do not hide an authorized service failure
    Given authorized inventory and completion requests returned 500
    And missing and revoked credential probes returned refusal statuses
    When the typed procedure interprets the captured snapshot
    Then the authorized access assessment is blocked
    And root cause, duration and broader availability remain unknown
    And the interpretation rule is not attributed to unobserved collector configuration

  Scenario: Quota constraints cannot grant admission
    Given PVC count and storage request quota have zero headroom
    And a proposed workload specification and active admission result are absent
    When the typed procedure renders quota facts
    Then exact resource names, units and headroom remain visible
    And admission and scheduling remain unknown

  Scenario: Policy declarations cannot certify packets or application authorization
    Given default isolation and additive selector-scoped allowances are captured
    And no packet probe was performed
    When the typed procedure renders every policy
    Then namespace and pod selectors inside one peer are conjoined
    And actual labels, endpoints, packet enforcement and application authorization remain unknown

  Scenario: Invalid model ordering must abstain
    Given the procedure supplies a complete bounded diagnostic catalog
    When model advice omits an action, changes a binding or adds an arbitrary instruction
    Then the composite answer is absent and advice is rejected
    And the deterministic baseline remains separately identified
    And no execution authority is granted

  Scenario: A single diagnostic bundle needs no model prioritization
    Given the typed procedure identifies exactly one required diagnostic bundle
    When the development baseline is evaluated
    Then no model request is necessary to choose its order
    And baseline quality cannot qualify the optional model adapter
