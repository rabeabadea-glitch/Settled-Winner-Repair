# Dataset – Combined Policies (Completeness + Conflicts)

This document describes the 3 XACML v3 policies that combine **completeness issues** and **inter-policy conflicts**. Each policy has both a coverage gap (causing `NotApplicable` for certain requests) and at least one conflict with another policy in this group. All three policies share the same action and resource scope: `approve_reservation` on `meeting_room` resources with `state = open`, which is what makes their conflicts structurally interrelated.

## Policy 01 — `urn:domain:university-smart-building:policy:combined:easy:01`

**File:** `policy_combined_easy_01.xml`  

### Description

A flat policy governing `approve_reservation` on `meeting_room` resources with `resource:state = open`. It also has a rule: Permit for `employee_staff`.

**Rules:**

| Rule | Effect | Condition |
|---|---|---|
| `permit-employee-open` | Permit | `role = employee_staff` |

### Completeness issue

The `subject:role` constraint in the policy target restricts the policy to `subject.role = employee_staff` only. The domain defines different state values, so any `approve_reservation` request on a `meeting_room` with `resource:state = open` and any other subject role value matches the target but not the rule → **NotApplicable**.

```
subject.role = administrator
resource.type = meeting_room
resource.state = open
action-id = approve_reservation
```

### Conflicts

**Conflict with `combined:medium:02` (Pair 1):**

```
subject.role = employee_staff
subject.type = regular_user
resource.type = meeting_room
resource.state = open
resource.sensitivity_level = public
action-id = approve_reservation
environment.time_calendar = exam_week
```

- `combined:easy:01`: target matches, `permit-employee-open` fires → **Permit**
- `combined:medium:02` (Child Policy A, `first-applicable`): target matches (`public`), rules evaluated in order: `permit-admin-public-internal` does not match (`regular_user ≠ administrator`); `permit-professional-public` does not match (`employee_staff ≠ professional_staff`); `deny-employee-internal` target matches (`employee_staff`) but Condition fails (`public ≠ internal`) → NotApplicable; `deny-public-internal-default` fires → **Deny**

**Conflict with `combined:hard:03` (Pair 2):**

```
subject.role = administrative_staff
subject.type = regular_user
subject.affiliation_group = research_lab_iot
resource.type = meeting_room
resource.state = open
resource.sensitivity_level = restricted
resource.occupancy = (absent)
resource.capacity = (absent)
action-id = approve_reservation
environment.time_calendar = exam_week
environment.special_event = none
```

- `combined:easy:01`: target matches, `permit-employee-open` fires → **Permit**
- `combined:hard:03` (Child PolicySet A → Policy A2): outer target matches, Child PolicySet A target matches (`special-event = none`), Policy A2 target matches (`restricted`), `normal-permit-admin-restricted` does not match (`regular_user ≠ administrator`), `normal-deny-restricted` fires → **Deny**

---

## Policy 02 — `urn:domain:university-smart-building:policyset:combined:medium:02`

**File:** `policy_combined_medium_02.xml`

### Description

Controls `approve_reservation` on open `meeting_room` resources, partitioned by `sensitivity-level`:

- **Child Policy A** (`first-applicable`, target: `sensitivity ∈ {public, internal}`): rules are evaluated in order — permits `administrator` (subject-type); permits `professional_staff` on `public` only (Condition-gated); explicitly denies `employee_staff` on `internal` rooms (Condition-gated); default Deny catch-all.
- **Child Policy B** (`deny-overrides`, target: `sensitivity = restricted`): permits `administrator` always; explicitly denies `phd_student` during `exam_week` (conflict rule, Condition-gated). Default Deny.

**Rules summary:**

| Policy | Rule | Effect | Condition |
|---|---|---|---|
| A | `permit-admin-public-internal` | Permit | `subject.type = administrator` |
| A | `permit-professional-public` | Permit | `role = professional_staff` AND `sensitivity = public` |
| A | `deny-employee-internal` | Deny | `role = employee_staff` AND `sensitivity = internal` |
| A | `deny-public-internal-default` | Deny | (catch-all) |
| B | `permit-admin-restricted` | Permit | `subject.type = administrator` |
| B | `deny-phd-restricted-exam-week` | Deny | `role = phd_student` AND `time-calendar = exam_week` |
| B | `deny-restricted-default` | Deny | (catch-all) |

**Note on combining algorithms:** Child Policy A uses `first-applicable`, so the rule order matters: administrator Permit is checked first, then professional_staff Permit, then employee_staff Deny on internal, then the catch-all Deny. This means `administrator` and `professional_staff` (on `public`) receive Permit before the catch-all fires, while all other subjects reach the default Deny. Child Policy B uses `deny-overrides`, where the unconditional catch-all Deny always fires and overrides any Permit except when no Deny rule is applicable — in practice, since `deny-restricted-default` is unconditional, it always produces Deny, making the sub-policy a "deny-all" (the `permit-admin-restricted` Permit is overridden).

### Completeness issue

The two child policies cover `sensitivity ∈ {public, internal, restricted}`. The domain defines five values: `public`, `internal`, `restricted`, `confidential`, `critical`. No child policy targets `confidential` or `critical`. Requests with those sensitivity values pass the outer PolicySet target but match no child policy target → **NotApplicable** (with `deny-overrides`, no applicable child policy produces NotApplicable at the PolicySet level).

```
subject.role = professional_staff
subject.type = regular_user
resource.type = meeting_room
resource.state = open
resource.sensitivity_level = confidential
action-id = approve_reservation
environment.time_calendar = exam_week
```

### Conflicts

**Conflict with `combined:hard:03` (Pair 3):**

```
subject.role = (absent)
subject.type = administrator
subject.affiliation_group = research_lab_iot
resource.type = meeting_room
resource.state = open
resource.sensitivity_level = restricted
resource.occupancy = (absent)
resource.capacity = (absent)
action-id = approve_reservation
environment.time_calendar = exam_week
environment.special_event = exam_session
```

- `combined:medium:02` (Child Policy B, `deny-overrides`): target matches (`restricted`), `permit-admin-restricted` fires → Permit, but `deny-restricted-default` also fires → Deny; `deny-overrides` → **Deny**
- `combined:hard:03` (Child PolicySet B): outer target matches, Child PolicySet B target matches (`special-event = exam_session`), Policy B1 (`exam-admin`) target matches (`administrator`), `exam-permit-admin` fires → **Permit**; `first-applicable` at PolicySet B → **Permit**

**Conflict with `combined:hard:03` (Pair 4):**

```
subject.role = professional_staff
subject.type = regular_user
resource.type = meeting_room
resource.state = open
resource.sensitivity_level = public
action-id = approve_reservation
environment.special_event = none
```

- `combined:medium:02` (Child Policy A, `first-applicable`): target matches (`public`), rules evaluated in order: `permit-admin-public-internal` does not match (`regular_user ≠ administrator`); `permit-professional-public` target matches (`professional_staff`) and Condition satisfied (`public`) → **Permit**; first-applicable stops here → **Permit**. PolicySet `deny-overrides`: Child Policy A = Permit, Child Policy B = NotApplicable → **Permit**
- `combined:hard:03` (Child PolicySet A): outer target matches, Child PolicySet A target matches (`special-event = none`), Policy A1 (`normal-public-internal`, `permit-overrides`) target matches (`public`): `normal-permit-admin` does not match (`regular_user ≠ administrator`); `normal-permit-employee` does not match (`professional_staff ≠ employee_staff`); `normal-deny-public-internal` fires → Deny; no Permit rule fired, `permit-overrides` → **Deny**; `first-applicable` at PolicySet A → **Deny**

---

## Policy 03 — `urn:domain:university-smart-building:policyset:combined:hard:03`

**File:** `policy_combined_hard_03.xml`

### Description

Governs `approve_reservation` on open `meeting_room` resources, partitioned by `special-event`:

- **Child PolicySet A** (target: `special-event = none`): normal operations. Two inner policies by sensitivity: public/internal permits `administrator` and `employee_staff`; restricted permits `administrator` and `employee_staff`.
- **Child PolicySet B** (target: `special-event = exam_session`): exam period. Two inner policies: Policy B1 permits `administrator` unconditionally; Policy B2 contains both conflict rules — Permit for `phd_student` + research lab + `restricted` + `exam_week` (Condition), and Deny for `employee_staff` when `occupancy > capacity / 2` (Condition using `integer-divide`). Also permits `employee_staff` when occupancy ≤ capacity/2.
- **Child PolicySet C** (target: `special-event = conference`): conference period. Permits `event_space_manager` and `administrator`; denies all others.

### Completeness issue

The outer `first-applicable` PolicySet dispatches on `special-event`. Three of five domain values are covered: `none`, `exam_session`, `conference`. The values **`fire_alarm`** and **`emergency`** are not targeted by any child PolicySet. Any request where `special-event = fire_alarm` or `emergency` passes the outer target but finds no matching child PolicySet → **NotApplicable**.

```
subject.role = event_space_manager
subject.type = regular_user
subject.affiliation_group = research_lab_iot
resource.type = meeting_room
resource.state = open
resource.sensitivity_level = restricted
resource.occupancy = (absent)
resource.capacity = (absent)
action-id = approve_reservation
environment.time_calendar = exam_week
environment.special_event = fire_alarm
```