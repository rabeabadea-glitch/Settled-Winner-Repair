# Dataset – Conflict Policies (Difficulty: Medium)

This document describes the 4 XACML v3 elements in the dataset affected by **inter-policy conflict** issues at the medium difficulty level. A conflict exists when two independent policies (or policy sets), evaluated against the same access request, return opposite decisions: one returns **Permit** and the other returns **Deny**. All conflicts are inter-policy.

All four elements govern the same action (`enter_lab`) on the same resource type (`lab`). Two elements are **PolicySets** (each containing two nested sub-policies) and two are standalone Policies. Medium-difficulty features include AND-conditions, PolicySets with internal combining logic, and overlapping environmental/resource constraints.

### Target containment

- **P01 ≡ P03**: identical targets (broadest scope).
- **P02 ⊂ P01 and P02 ⊂ P03**: P02 adds `sensitivity-level = restricted`.
- **P04 ⊂ P01 and P04 ⊂ P03**: P04 adds `time-calendar = office_hours` and `sensitivity-level = internal`.
- **P02 ∩ P04 = ∅**: P02 requires `restricted`, P04 requires `internal`; since `sensitivity-level` is single-valued, no request can match both targets simultaneously.

---

## Policy 01 — `urn:domain:university-smart-building:policy:conflict:medium:01`

**File:** `policy_conflict_medium_01.xml`

### Description

General lab entry policy. Grants `enter_lab` access to subjects with role `phd_student` (via Rule Target) and to subjects with role `teaching_research_assistant` (via Condition). The `deny-unless-permit` algorithm implicitly denies all other subjects.

**Rules:**

| Rule | Effect | Matching mechanism | Condition |
|---|---|---|---|
| `permit-phd-enter` | Permit | Rule Target | `role = phd_student` |
| `permit-tra-enter` | Permit | Condition (`Apply`) | `role = teaching_research_assistant` |

**Completeness:** The `deny-unless-permit` algorithm always returns Permit or Deny. No NotApplicable is possible.

---

## PolicySet 02 — `urn:domain:university-smart-building:policyset:conflict:medium:02`

**File:** `policy_conflict_medium_02.xml`

### Description

Restricted-lab access policy set. Applies to labs with `sensitivity-level = restricted`. Composed of two sub-policies: a **security clearance gate** that permits `security_staff` with `security_team` affiliation, and an **explicit denial list** for research roles. The `permit-overrides` combining algorithm at the PolicySet level ensures that the security permit takes precedence over any concurrent Deny results.

**Sub-policy A** — `conflict:medium:02a` — Security clearance gate
- **Target:** empty (matches all requests in PolicySet scope)
- **Rule:** Permits `security_staff` AND `security_team` (AND-condition with two `string-equal` checks); all others implicitly denied
- `security_staff` ∧ `security_team` → Permit; everyone else → Deny

**Sub-policy B** — `conflict:medium:02b` — Research role denials
- **Target:** empty (matches all requests in PolicySet scope)
- **Rules:** Denies `phd_student` (Rule Target), denies `teaching_research_assistant` (Condition), catch-all Deny
- All subjects → Deny (no Permit rules exist)

**Composite behavior:**

| Subject | Sub-A | Sub-B | PolicySet result |
|---|---|---|---|
| `security_staff` ∧ `security_team` | Permit | Deny | **Permit** (permit-overrides) |
| `phd_student` | Deny | Deny | **Deny** |
| `teaching_research_assistant` | Deny | Deny | **Deny** |
| Any other subject | Deny | Deny | **Deny** |

**Completeness:** Sub-A always returns Permit or Deny (deny-unless-permit). Sub-B always returns Deny (first-applicable with catch-all). The PolicySet with `permit-overrides` always returns Permit or Deny.

### Conflicts with Policy 01

P02's target is a subset of P01's target. For requests involving `restricted` labs, both are evaluated.

**Conflict (a) — `phd_student` enters a restricted lab:**
```
subject.role = phd_student
resource.type = lab
resource.sensitivity-level = restricted
action-id = enter_lab
subject.affiliation-group = (absent)
```
- **P01**: `permit-phd-enter` fires → **Permit**
- **P02**: Sub-A Deny (AND fails), Sub-B `deny-phd-restricted` fires → both Deny, no Permit → **Deny**

**Conflict (b) — `security_staff` (security_team) enters a restricted lab:**
```
subject.role = security_staff
subject.affiliation-group = security_team
resource.type = lab
resource.sensitivity-level = restricted
action-id = enter_lab
```
- **P01**: no Permit rule fires → **Deny** (deny-unless-permit)
- **P02**: Sub-A Permit (AND satisfied) → **Permit** (overrides Sub-B Deny)

Conflicts (a) arises because P01 broadly permits research roles without considering sensitivity level, while P02 locks down restricted labs. Conflict (b) is the reverse: P02 permits security staff that P01's closed permit list does not cover.

---

## PolicySet 03 — `urn:domain:university-smart-building:policyset:conflict:medium:03`

**File:** `policy_conflict_medium_03.xml`

### Description

Lab access governance policy set. Combines two independent restrictions: a **weekend lockdown** and an **external-contractor ban**. The `permit-unless-deny` algorithm at the PolicySet level means any Deny from either sub-policy propagates as the final decision; if neither sub-policy returns Deny, the result is Permit.

**Sub-policy A** — `conflict:medium:03a` — Weekend lab lockdown
- **Target:** `time-calendar = weekend_only` (only applies during weekends)
- **Rule:** Permits `security_staff` via Condition; implicitly denies all others
- When active (weekends): only `security_staff` → Permit, everyone else → Deny
- When inactive (non-weekends): NotApplicable (target does not match)

**Sub-policy B** — `conflict:medium:03b` — External contractor ban
- **Target:** empty (always matches within PolicySet scope)
- **Rule:** Denies subjects with `affiliation-group = external_contractor_group` via Rule Target
- `external_contractor_group` → Deny; everyone else → Permit

**Composite behavior:**

| Time period | External contractor? | Sub-A | Sub-B | PolicySet result |
|---|---|---|---|---|
| Non-weekend | No | NotApplicable | Permit | **Permit** |
| Non-weekend | Yes | NotApplicable | Deny | **Deny** |
| Weekend | No, role = `security_staff` | Permit | Permit | **Permit** |
| Weekend | Yes, role = `security_staff` | Permit | Deny | **Deny** |
| Weekend | No, role ≠ `security_staff` | Deny | Permit | **Deny** |
| Weekend | Yes, role ≠ `security_staff` | Deny | Deny | **Deny** |

**Completeness:** The `permit-unless-deny` algorithm at the PolicySet level always returns Permit or Deny. No NotApplicable is possible.

### Conflicts with Policy 01

P01 and P03 have identical targets; both are evaluated for every `lab` + `enter_lab` request.

**Conflict (c) — `undergraduate_student` enters a lab (non-weekend, non-external):**
```
subject.role = undergraduate_student
subject.affiliation-group = computer_science_department
resource.type = lab
action-id = enter_lab
time-calendar = office_hours
```
- **P01**: no Permit rule fires → **Deny** (deny-unless-permit)
- **P03**: Sub-A: NotApplicable, Sub-B: Permit (not external) → **Permit**

**Conflict (d) — `phd_student` enters a lab during a weekend (non-external):**
```
subject.role = phd_student
subject.affiliation-group = research_lab_ai
resource.type = lab
action-id = enter_lab
time-calendar = weekend_only
```
- **P01**: `permit-phd-enter` fires → **Permit**
- **P03**: Sub-A: Deny (not `security_staff`), Sub-B: Permit → **Deny** (one Deny → PolicySet Deny)

### Conflicts with PolicySet 02

P02's target is a subset of P03's target. For requests involving `restricted` labs:

**Conflict (e) — `security_staff` (non-security_team) enters a restricted lab during a weekend:**
```
subject.role = security_staff
subject.affiliation-group = computer_science_department
resource.type = lab
resource.sensitivity-level = restricted
action-id = enter_lab
time-calendar = weekend_only
```
- **P02**: Sub-A AND fails (affiliation ≠ `security_team`), Sub-A Deny; Sub-B Deny → no Permit → **Deny**
- **P03**: Sub-A: Permit (`security_staff`), Sub-B: Permit (not external) → **Permit**

---

## Policy 04 — `urn:domain:university-smart-building:policy:conflict:medium:04`

**File:** `policy_conflict_medium_04.xml`

### Description

Office-hours internal-lab entry policy. During `office_hours`, for labs with `sensitivity-level = internal`, permits `contractor_vendor` subjects affiliated with the `external_contractor_group` (via AND-condition) and `undergraduate_student` subjects (via Rule Target). Explicitly denies `phd_student` (via Condition). All remaining subjects are denied by a catch-all rule.

**Rules:**

| Rule | Effect | Matching mechanism | Condition |
|---|---|---|---|
| `permit-contractor-office` | Permit | Condition (`and` + `string-equal` × 2) | `role = contractor_vendor` AND `affiliation-group = external_contractor_group` |
| `permit-undergrad-office` | Permit | Rule Target | `role = undergraduate_student` |
| `deny-phd-office` | Deny | Condition (`Apply`) | `role = phd_student` |
| `deny-default` | Deny | — (unconditional) | any subject |

**Completeness:** The unconditional `deny-default` ensures at least one rule always applies. With `first-applicable`, every request produces Permit or Deny. No NotApplicable is possible.

### No conflicts with PolicySet 02

P02 requires `sensitivity-level = restricted` while P04 requires `sensitivity-level = internal`. Since `sensitivity-level` is single-valued, no request can match both targets simultaneously. The two elements are **target-disjoint**.

### Conflicts with Policy 01

P04's target is a subset of P01's target.

**Conflict (f) — `contractor_vendor` (external) enters an internal lab during office hours:**
```
subject.role = contractor_vendor
subject.affiliation-group = external_contractor_group
resource.type = lab
resource.sensitivity-level = internal
action-id = enter_lab
time-calendar = office_hours
```
- **P01**: no Permit rule fires → **Deny**
- **P04**: `permit-contractor-office` fires → **Permit**

**Conflict (g) — `phd_student` enters an internal lab during office hours:**
```
subject.role = phd_student
subject.affiliation-group = research_lab_ai
resource.type = lab
resource.sensitivity-level = internal
action-id = enter_lab
time-calendar = office_hours
```
- **P01**: `permit-phd-enter` fires → **Permit**
- **P04**: `deny-phd-office` fires → **Deny**

### Conflicts with PolicySet 03

P04's target is a subset of P03's target.

**Conflict (h) — `phd_student` enters an internal lab during office hours (non-external):**
```
subject.role = phd_student
subject.affiliation-group = research_lab_ai
resource.type = lab
resource.sensitivity-level = internal
action-id = enter_lab
time-calendar = office_hours
```
- **P03**: Sub-A: NotApplicable (not weekend), Sub-B: Permit (not external) → **Permit**
- **P04**: `deny-phd-office` fires → **Deny**

**Conflict (i) — `contractor_vendor` (external) enters an internal lab during office hours:**
```
subject.role = contractor_vendor
subject.affiliation-group = external_contractor_group
resource.type = lab
resource.sensitivity-level = internal
action-id = enter_lab
time-calendar = office_hours
```
- **P03**: Sub-A: NotApplicable, Sub-B: Deny (external) → **Deny**
- **P04**: `permit-contractor-office` fires → **Permit**