# Dataset – Completeness Policies (Difficulty: Hard)

This document describes the 4 XACML v3 policies in the dataset, all affected by **completeness** issues at the hard difficulty level. For each policy, the document covers: its purpose, the rules it contains, and a precise explanation of the coverage gap that causes `NotApplicable` to be returned.

## Policy 09 — `urn:domain:university-smart-building:policyset:completeness:hard:01`

**File:** `policy_completeness_hard_01.xml`

### Description

A three-level `PolicySet` hierarchy governing physical access (`enter_lab`, `open_room`) across two building areas (`area_a`, `area_b`). The outer `PolicySet` has an empty target and delegates to two child `PolicySet` elements (one per area), each of which further delegates to two inner `Policy` elements (one for `security-level = normal`, one for `security-level = restricted_access`).

Each innermost policy contains:
- A **Permit** rule that checks subject role AND a `dateTime` range condition using `dateTime-greater-than-or-equal` / `dateTime-less-than-or-equal` against a window of `[2020-01-01T07:00:00, 2099-12-31T20:00:00]`.
- A **Deny** rule that is also handled by a `dateTime` Condition, but uses a shorter window `[08:00, 19:00]`, creating a thin permitted band at the edges.

**Rule structure (per inner policy):**

| Rule | Effect | Condition |
|---|---|---|
| `*-permit` | Permit | role ∈ {staff, student/admin} AND `currentDateTime` ∈ [07:00, 20:00] |
| `*-deny` | Deny | `currentDateTime` ∈ [08:00, 19:00] |

### Completeness Issue

The gap is distributed symmetrically across all four innermost policies and is compounded by the 3-level nesting, making it extremely hard to spot manually.

**Primary gap — night window:** Any request where `currentDateTime` is before `07:00` or after `20:00` fails both the Permit Condition (`dateTime` out of range) and the Deny Condition (also out of range). Both rules return `NotApplicable`. With `deny-overrides` and no applicable rules, each inner policy returns `NotApplicable`. This bubbles up through both child `PolicySet` levels to the outer `PolicySet` → **NotApplicable**.

**Example uncovered request:**
```
subject.role = teaching_research_assistant
subject.type = regular_user
action-id = open_room
environment.physical-location = gym_area
environment.security-level = normal
environment.current-dateTime = 2026-03-15T02:30:00
```

---

## Policy 10 — `urn:domain:university-smart-building:policy:completeness:hard:02`

**File:** `policy_completeness_hard_02.xml`  

### Description

## Policy 10 — `urn:domain:university-smart-building:policy:completeness:hard:02`

**File:** `policy_completeness_hard_02.xml`  
**Type:** `Policy` (combining: `first-applicable`, all logic inside `Condition` elements)  
**Data types involved:** `integer` (occupancy, capacity, arithmetic), `boolean` (emergencyState)

---

### Description

Controls access to a classroom (`enter_room` on `classroom`) based on real-time occupancy relative to capacity and emergency conditions.  

The policy defines four ordered rules evaluated using the **first-applicable** combining algorithm:

| Order | Rule | Effect | Condition (simplified) |
|------|------|--------|------------------------|
| 1 | `deny-emergency` | Deny | `emergencyState = true` |
| 2 | `permit-admin-slight-overflow` | Permit | `subject.type = administrator` AND `emergencyState = false` AND `occupancy ≤ capacity + 2` |
| 3 | `deny-over-capacity` | Deny | `emergencyState = false` AND `occupancy > capacity` |
| 4 | `permit-under-capacity` | Permit | `subject.type ∈ {regular_user, administrator}` AND `emergencyState = false` AND `occupancy < capacity` |

### Completeness Issue

The integer × boolean product space has an uncovered cell that requires simultaneous reasoning over three attributes of two different data types.

**Primary gap:** When all of the following hold simultaneously:
- `subject.type = regular_user`
- `emergencyState = false`
- `occupancy = capacity`

### Rule Evaluation

- `deny-emergency`: not applicable (`emergencyState = false`)
- `permit-admin-slight-overflow`: not applicable (subject is not administrator)
- `deny-over-capacity`: not applicable (`occupancy` is not strictly greater than `capacity`)
- `permit-under-capacity`: not applicable (`occupancy` is not strictly less than `capacity`)

**Example uncovered request (NotApplicable):**
```
subject.type = regular_user
resource.type = classroom
action-id = enter_room
environment.occupancy = 0
environment.emergency-state = false
environment.capacity = 0
```

## Policy 11 — `urn:domain:university-smart-building:policyset:completeness:hard:03`

**File:** `policy_completeness_hard_03.xml`  

### Description

Governs `reserve_room` and `reserve_lab` actions through three specialised child policies, combined with `permit-overrides`:

- **Policy A – Tenant/Apartment:** permits `short_term_tenant` to reserve an `apartment` when `currentDate` is within `[availabilityStartDate, availabilityEndDate]` and resource state is `open`. Denies when `currentDate < availabilityStartDate`.
- **Policy B – Contractor/Meeting Room:** permits `contractor_vendor` to reserve a `meeting_room` when `currentDate ≤ 2025-06-30` and the room is not `under_maintenance`. Denies when past deadline AND not under maintenance.
- **Policy C – PhD/Lab:** permits `phd_student` to `reserve_lab` during `exam_week` within the availability window. Denies outside `exam_week`.

### Completeness Issue

Two independent gaps exist, one per child policy.

**Gap in Policy A:** When `currentDate > availabilityEndDate` AND `resource.state ∈ {closed, under_maintenance}`:
- Permit Condition fails (`state != open`)
- Deny Condition fails (`currentDate >= availabilityStartDate`, so `date-less-than` is false)
- → Policy A: **NotApplicable**. Policies B and C don't match apartment/short_term_tenant → overall **NotApplicable**.

**Gap in Policy B:** When `contractor_vendor` requests `reserve_room` on a `meeting_room` with `state = under_maintenance` AND `currentDate > 2025-06-30`:
- Permit Condition fails (`state = under_maintenance`)
- Deny Condition fails (guards against `under_maintenance` explicitly via `NOT`)
- → Policy B: **NotApplicable**. Policies A and C don't match → overall **NotApplicable**.

**Example uncovered requests (NotApplicable):**
```
# Gap A
subject.role = short_term_tenant
resource.type = apartment
resource.state = closed
action-id = reserve_room
current-date = 2027-01-01
avail-end-date = 2026-12-31

# Gap B
subject.role = contractor_vendor
resource.type = meeting_room
resource.state = under_maintenance
action-id = reserve_room
current-date = 2028-01-01
```

---

## Policy 12 — `urn:domain:university-smart-building:policyset:completeness:hard:04`

**File:** `policy_completeness_hard_04.xml`  

### Description

Governs `configure_device` (on `sensor`/`access_control_panel`) and `override_lock` (on `smart_lock`) for IoT and security staff. Two child policies cover each action:

**Policy A – configure_device rules:**

| Rule | Effect | Condition |
|---|---|---|
| `permit-configure-trusted` | Permit | role ∈ {iot_staff, ict_staff} AND `device-trust-level = high_trust` AND security-level ∈ {`normal`, `restricted_access`} |
| `permit-configure-sysadmin` | Permit | role = `system_administrator` AND security-level = `restricted_access` |
| `deny-configure-lockdown` | Deny | security-level = `lockdown` |
| `deny-configure-untrusted` | Deny | device-trust-level ∈ {`untrusted`, `restricted`} |

**Policy B – override_lock rules:**

| Rule | Effect | Condition |
|---|---|---|
| `permit-override-lockdown-occupied` | Permit | role ∈ {`security_guard`, `security_supervisor`} AND security-level = `lockdown` AND `occupancy > 0` |
| `permit-override-normal-emergency-officer` | Permit | role = `emergency_response_officer` AND security-level = `normal` |
| `deny-override-lockdown-empty` | Deny | security-level = `lockdown` AND `occupancy = 0` |
| `deny-override-restricted-non-security` | Deny | security-level = `restricted_access` AND role ≠ `security_staff` |

### Completeness Issue

The domain attribute `security-level` has four values: `normal`, `lockdown`, `evacuation_mode`, `restricted_access`. **`evacuation_mode` is never referenced in any Condition in either child policy.** This creates a single, cross-cutting gap that affects both policies simultaneously.

**Gap in Policy A (configure_device):** With `device-trust-level = high_trust` and `security-level = evacuation_mode`:
- Permit rules: security-level not in {`normal`, `restricted_access`} → fail
- `deny-configure-lockdown`: security-level ≠ `lockdown` → fails
- `deny-configure-untrusted`: device-trust-level ≠ untrusted/restricted → fails
- → **NotApplicable**

**Gap in Policy B (override_lock):** With `security-level = evacuation_mode` and any occupancy:
- B-P1: requires `lockdown` → fails
- B-P2: requires `normal` → fails
- B-D1: requires `lockdown` → fails
- B-D2: requires `restricted_access` → fails
- → **NotApplicable**

**Combined effect:** With `deny-overrides` at the outer PolicySet level and both child policies returning NotApplicable, the entire PolicySet returns **NotApplicable** for **all** requests under `evacuation_mode`, regardless of action, resource, role, or occupancy. This is semantically critical: `evacuation_mode` is exactly the scenario where access decisions matter most.

**Example uncovered requests (NotApplicable):**
```
subject.role = iot_building_systems_staff
resource.type = sensor
action-id = configure_device
environment.security-level = evacuation_mode
environment.device-trust-level = high_trust

# override_lock under evacuation_mode
subject.role = security_supervisor
resource.type = smart_lock
action-id = override_lock
environment.security-level = evacuation_mode
environment.occupancy = 12
```