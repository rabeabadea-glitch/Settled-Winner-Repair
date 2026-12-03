# Dataset – Completeness Policies (Difficulty: Medium)

This document describes the 4 XACML v3 policies in the dataset, all affected by **completeness** issues at the medium difficulty level. For each policy, the document covers: its purpose, the rules it contains, and a precise explanation of the coverage gap that causes `NotApplicable` to be returned.

## Policy 05 — `urn:domain:university-smart-building:policyset:completeness:medium:01`

**File:** `policy_completeness_medium_01.xml`  

### Description

A `PolicySet` with an **empty target** (applies to every request) that delegates access control to two specialised child policies:

- **Policy A – Students:** grants `student_learner` subjects the right to perform `unlock_door` on `smart_lock` resources, provided they hold `lab_zone` or `classroom_zone` authorisation (evaluated via a `Condition`). All other subjects are denied.
- **Policy B – Visitors:** grants `delegated_guest` subjects the right to `open_room` on `meeting_room` resources during a `conference` event. All other subjects are denied.

**Rules summary:**

| Child Policy | Rule | Effect | Condition |
|---|---|---|---|
| Students | `permit-student-unlock` | Permit | `role = student_learner` AND (`authorized-zones = lab_zone` OR `classroom_zone`) |
| Students | `deny-student-policy-default` | Deny | (any subject) |
| Visitors | `permit-guest-open-meeting` | Permit | `role = delegated_guest` AND `special-event = conference` |
| Visitors | `deny-visitor-policy-default` | Deny | (any subject) |

### Completeness Issue

The `PolicySet` target is empty, so it matches every incoming request. However, the two inner policies each declare an explicit target that restricts them to a single `(resource-type, action)` pair:

- Policy A: `resource.type = smart_lock` AND `action-id = unlock_door`
- Policy B: `resource.type = meeting_room` AND `action-id = open_room`

Any request whose `(resource-type, action)` pair does not match either inner target (e.g., `action-id = configure_device` on a `sensor` resource) passes through the `PolicySet` target but is not picked up by any child policy. Under `first-applicable` combining, no policy gets activated and the result is **NotApplicable**.

**Example uncovered request:**
```
subject.role = teaching_research_assistant
subject.authorized_zones = classroom_zone
resource.type = smart_lock
action-id = open_room
environment.special_event = conference
```

---

## Policy 06 — `urn:domain:university-smart-building:policy:completeness:medium:02`

**File:** `policy_completeness_medium_02.xml`  

### Description

The policy ontrols `read_file` and `edit_file` access to `document` resources. Two Permit rules allow members of `research_lab_ai` or `research_lab_iot` to read documents with sensitivity `restricted` or `confidential`, and to edit documents with sensitivity `confidential`, both within the 08:00–18:00 time window (checked via `time-in-range` inside a `Condition`).

**Rules summary:**

| Rule | Effect | Condition (simplified) |
|---|---|---|
| `permit-lab-read` | Permit | `action = read_file` AND affiliation ∈ {`research_lab_ai`, `research_lab_iot`} AND sensitivity ∈ {`restricted`, `confidential`} AND time ∈ [08:00, 18:00] |
| `permit-lab-edit` | Permit | `action = edit_file` AND affiliation ∈ {`research_lab_ai`, `research_lab_iot`} AND sensitivity = `confidential` AND time ∈ [08:00, 18:00] |

### Completeness Issue

The sensitivity-level domain includes five values: `public`, `internal`, `restricted`, `confidential`, `critical`. Both Permit rule `Condition` elements enumerate only `restricted` and/or `confidential`. The value **`critical`** is never listed in any `Condition` branch.

For the two covered actions (`read_file`, `edit_file`) on a `critical` document, both Permit rule Conditions evaluate to `false`. The true NotApplicable gap arises for all other actions on a `critical` document: since the Deny rule is scoped to `read_file` and `edit_file` only, actions like `delete_file`, `write_file`, or `create_file` match the policy target (`resource.type = document`) but no rule target, hence the policy effect is **NotApplicable**.

**Example uncovered request:**
```
subject.affiliation = research_lab_iot
resource.type = document
resource.sensitivity = confidential
action-id = edit_file
environment.time = 19:01:51
```

---

## Policy 07 — `urn:domain:university-smart-building:policyset:completeness:medium:03`

**File:** `policy_completeness_medium_03.xml`  

### Description

A `PolicySet` that manages `unlock_door` across the building by delegating to per-floor child policies. The outer target matches all `unlock_door` requests. Two child policies handle specific floors:

- **Policy A – Floor 0:** permits `regular_user` and `visitor_guest` subjects to unlock doors on `floor_0` on weekdays (`week_only`). Default deny for everything else on that floor.
- **Policy B – Floor 1:** permits `employee_staff` and `administrator` subjects to unlock doors on `floor_1` unconditionally. Default deny for everything else on that floor.

**Rules summary:**

| Child Policy | Rule | Effect | Condition |
|---|---|---|---|
| Floor 0 | `permit-floor0-users` | Permit | (`type = regular_user` OR `type = visitor_guest`) AND `time-calendar = week_only` |
| Floor 0 | `deny-floor0-default` | Deny | (any subject) |
| Floor 1 | `permit-floor1-staff` | Permit | `role = employee_staff` OR `type = administrator` |
| Floor 1 | `deny-floor1-default` | Deny | (any subject) |

### Completeness Issue

The physical-location domain defines different floor and area values: `floor_0`, `floor_1`, `floor_2`, `floor_3`, `area_a`, `area_b` etc. The two child policies only declare targets for `floor_0` and `floor_1`. Any `unlock_door` request where `physical-location = floor_2` or `floor_3` passes the outer `PolicySet` target (action matches) but does not match either child policy target. With `permit-overrides` combining and no applicable child policy, the `PolicySet` returns **NotApplicable**.

**Example uncovered request:**
```
subject.role = (absent)
subject.type = visitor_guest
action-id = unlock_door
environment.physical-location = area_a
environment.time_calendar = week_only
```

---

## Policy 08 — `urn:domain:university-smart-building:policy:completeness:medium:04`

**File:** `policy_completeness_medium_04.xml`

### Description

The policy controls space reservations (`reserve_room`) for staff and students. The policy has an **empty target**, so it is evaluated for every request. Coverage is entirely delegated to rule-level targets and `Condition` elements using `time-in-range`:

- **Rule 1:** permits `employee_staff` to perform `reserve_room` on `meeting_room` resources between 07:00 and 20:00.
- **Rule 2:** permits `student_learner` to perform `reserve_room` on `classroom` resources between 08:00 and 21:00.
- **Rule 3:** denies any other `reserve_room` request, but only when the resource type is `meeting_room` or `classroom`.

**Rules summary:**

| Rule | Effect | Target scope |
|---|---|---|
| `permit-staff-reserve-meeting` | Permit | `action = reserve_room` AND `resource = meeting_room` AND `role = employee_staff` |
| `permit-student-reserve-classroom` | Permit | `action = reserve_room` AND `resource = classroom` AND `role = student_learner` |
| `deny-reserve-covered-resources` | Deny | `action = reserve_room` AND `resource ∈ {meeting_room, classroom}` |

### Completeness Issue

The policy target is empty, meaning the policy is always evaluated. The Deny rule explicitly limits itself to the two resource types already covered by the Permit rules (`meeting_room`, `classroom`). The domain contains additional bookable resource types, including `lab`, `gym`, and `library`, for which the action `reserve_room` is semantically applicable. No rule has a target matching `reserve_room` on any of these resource types, so those requests match the empty policy target but no rule, hence the policy effect is **NotApplicable**.

A second, independent gap: the domain defines a distinct action `reserve_lab`, which is never mentioned in any rule target. All `reserve_lab` requests, regardless of resource type or subject role, fall through the empty policy target and find no matching rule, hence the policy effect is **NotApplicable**.

**Example uncovered requests:**
```
subject.role = phd_student, resource.type = lab, action = reserve_room
subject.role = employee_staff, resource.type = gym, action = reserve_room
subject.role = student_learner, resource.type = lab, action = reserve_lab
```