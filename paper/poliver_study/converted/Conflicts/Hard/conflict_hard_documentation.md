# Dataset – Conflict Policies (Difficulty: Hard)

This document describes the 4 XACML v3 elements in the dataset affected by **inter-policy conflict** issues at the hard difficulty level. A conflict exists when two independent policies (or policy sets), evaluated against the same access request, return opposite decisions: one returns **Permit** and the other returns **Deny**. All conflicts are inter-policy.

All four elements govern the same action (`unlock_door`) on the same resource type (`smart_lock`). One element is a standalone Policy and three are PolicySets — two of which contain **nested PolicySets** (three levels of nesting). 

### Target containment

- **P02 ⊂ P01, P03 ⊂ P01, P04 ⊂ P01**: P01 has the broadest target.
- **P02 ∩ P03 = ∅**: `restricted_area ≠ server_room_area` (single-valued `physical-location`).
- **P02 ∩ P04 ≠ ∅**: a request can specify both `restricted_area` and `lockdown`.
- **P03 ∩ P04 ≠ ∅**: a request can specify both `server_room_area` and `lockdown`.

---

## Policy 01 — `urn:domain:university-smart-building:policy:conflict:hard:01`

**File:** `policy_conflict_hard_01.xml`

### Description

General smart-lock unlock policy. Uses `first-applicable` ordering to establish a priority chain: lockdown and full-capacity denials have the highest priority, followed by an emergency-officer permit that bypasses the untrusted-device check, then the untrusted-device deny, then named role permits, and finally a catch-all permit.

**Rules (in evaluation order):**

| # | Rule | Effect | Matching mechanism | Semantics |
|---|---|---|---|---|
| 1 | `deny-lockdown` | Deny | Rule Target | `security-level = lockdown` → Deny unconditionally |
| 2 | `deny-full-capacity` | Deny | Condition | `occupancy >= capacity` → Deny (integer comparison) |
| 3 | `permit-emergency-officer` | Permit | Condition | `role = emergency_response_officer` → Permit (bypasses rule 4) |
| 4 | `deny-untrusted-device` | Deny | Condition | `device-trust-level = untrusted` → Deny non-emergency subjects |
| 5 | `permit-security-supervisor` | Permit | Rule Target | `role = security_supervisor` (only reached if trusted) |
| 6 | `permit-facility-manager` | Permit | Condition | `role = facility_manager` (only reached if trusted) |
| 7 | `permit-default` | Permit | — (unconditional) | catch-all for remaining trusted subjects |

**Completeness:** Under `first-applicable`, the unconditional `permit-default` (rule 7) guarantees a result is always reached. No NotApplicable is possible.

---

## PolicySet 02 — `urn:domain:university-smart-building:policyset:conflict:hard:02`

**File:** `policy_conflict_hard_02.xml`

### Description

Restricted-area door unlock policy set. Only specific security roles and trusted facility/maintenance managers may unlock smart locks in `restricted_area`. Composed of a **nested PolicySet** (two inner policies for security roles) and a **standalone Policy** (two AND-gated permits for facility/maintenance + high_trust), combined with `deny-unless-permit`.

**Sub-component A (nested PolicySet)** — `conflict:hard:02inner`
- **P02a1** (`deny-unless-permit`): Permits `security_guard` (Rule Target)
- **P02a2** (`deny-unless-permit`): Permits `security_supervisor` (Condition)
- Either inner Policy Permit → sub-component Permit; else → Deny

**Sub-policy B** — `conflict:hard:02b`
- **permit-facility-manager-trusted:** AND(`facility_manager`, `high_trust`) → Permit
- **permit-maintenance-trusted:** AND(`maintenance_worker`, `high_trust`) → Permit
- **deny-default-restricted:** catch-all → Deny

**Composite behavior:**

| Subject | Sub-A | Sub-B | PolicySet result |
|---|---|---|---|
| `security_guard` | Permit | Deny | **Permit** |
| `security_supervisor` | Permit | Deny | **Permit** |
| `facility_manager` + `high_trust` | Deny | Permit | **Permit** |
| `maintenance_worker` + `high_trust` | Deny | Permit | **Permit** |
| Any other subject | Deny | Deny | **Deny** |

**Completeness:** `deny-unless-permit` always returns Permit or Deny. No NotApplicable is possible.

### Conflicts with Policy 01

P02's target is a subset of P01's.

**Conflict (a) — `system_administrator` unlocks door in restricted area (normal, trusted):**
```
subject.role = system_administrator
resource.type = smart_lock
action-id = unlock_door
physical-location = restricted_area
security-level = normal
device-trust-level = high_trust
occupancy = 5
capacity = 50
```
- **P01**: rules 1–4 don't fire → rule 7 `permit-default` → **Permit**
- **P02**: Sub-A Deny (not security role), Sub-B deny-default → **Deny**

**Conflict (b) — `security_guard` unlocks door in restricted area during lockdown:**
```
subject.role = security_guard
resource.type = smart_lock
action-id = unlock_door
physical-location = restricted_area
security-level = lockdown
device-trust-level = high_trust
occupancy = 5
capacity = 50
```
- **P01**: rule 1 `deny-lockdown` fires → **Deny**
- **P02**: Sub-A Permit (`security_guard`) → **Permit**

---

## PolicySet 03 — `urn:domain:university-smart-building:policyset:conflict:hard:03`

**File:** `policy_conflict_hard_03.xml`

### Description

Server-room door unlock policy set. Combines a **business-hours time gate** with a **role-based access gate** using `permit-unless-deny`. The time gate uses `not` + `time-in-range` to deny outside 08:00–20:00. The role gate is a nested PolicySet with three inner policies — one per authorized role: `system_administrator`, `ict_network_staff`, and `building_administrator`.

**Sub-policy A** — `conflict:hard:03a`
- **deny-outside-business-hours:** `NOT time-in-range(current-time, 08:00, 20:00)` → Deny
- **permit-business-hours:** catch-all Permit (only reached during business hours because deny-overrides would pick the Deny if outside hours)

**Sub-component B (nested PolicySet)** — `conflict:hard:03inner`
- **P03b** (`deny-unless-permit`): Permits `system_administrator` (Rule Target)
- **P03c** (`deny-unless-permit`): Permits `ict_network_staff` (Condition)
- **P03d** (`deny-unless-permit`): Permits `building_administrator` (Rule Target)

**Composite behavior:**

| Time | Role | Sub-A | Sub-B | PolicySet result |
|---|---|---|---|---|
| Business hours | `system_administrator` | Permit | Permit | **Permit** |
| Business hours | `ict_network_staff` | Permit | Permit | **Permit** |
| Business hours | `building_administrator` | Permit | Permit | **Permit** |
| Business hours | Any other role | Permit | Deny | **Deny** |
| Outside hours | Any role | Deny | — | **Deny** |

**Completeness:** `permit-unless-deny` returns Deny if any Deny, Permit otherwise. Both sub-components always return Permit or Deny. No NotApplicable is possible.

### Conflicts with Policy 01

P03's target is a subset of P01's.

**Conflict (c) — `facility_manager` unlocks server-room door during business hours (normal, trusted):**
```
subject.role = facility_manager
resource.type = smart_lock
action-id = unlock_door
physical-location = server_room_area
security-level = normal
device-trust-level = high_trust
current-time = 10:00:00
occupancy = 5
capacity = 50
```
- **P01**: rules 1–4 don't fire, rule 6 `permit-facility-manager` → **Permit**
- **P03**: Sub-A Permit (business hours), Sub-B Deny (not admin/ict/building_admin) → **Deny**

**Conflict (d) — `system_administrator` unlocks server-room door during lockdown (business hours):**
```
subject.role = system_administrator
resource.type = smart_lock
action-id = unlock_door
physical-location = server_room_area
security-level = lockdown
device-trust-level = high_trust
current-time = 10:00:00
occupancy = 5
capacity = 50
```
- **P01**: rule 1 `deny-lockdown` fires → **Deny**
- **P03**: Sub-A Permit, Sub-B Permit (admin) → **Permit**

---

## PolicySet 04 — `urn:domain:university-smart-building:policyset:conflict:hard:04`

**File:** `policy_conflict_hard_04.xml`

### Description

Lockdown emergency unlock policy set. During `lockdown`, only `emergency_response_officer` (provided they are not a `device_entity` or `visitor_guest`) and `security_supervisor` may unlock smart locks. Sub-policy A uses `first-applicable` with order-dependent deny/permit rules: device/visitor denies are evaluated **before** the emergency permit, ensuring automated or visitor accounts with emergency privileges cannot unlock doors during lockdown. Sub-policy B uses `deny-unless-permit` for security supervisor access.

**Sub-policy A** — `conflict:hard:04a`
- **deny-device-lockdown:** `subject-type = device_entity` → Deny (Rule Target, fires before permit)
- **deny-visitor-lockdown:** `subject-type = visitor_guest` → Deny (Condition, fires before permit)
- **permit-emergency-officer:** `role = emergency_response_officer` → Permit (only for non-device, non-visitor)
- **deny-default-emergency:** catch-all → Deny

**Sub-policy B** — `conflict:hard:04b`
- **permit-security-supervisor-lockdown:** `role = security_supervisor` (Rule Target)
- Implicit Deny for all others.

**Composite behavior (permit-overrides):**

| Subject | Sub-A | Sub-B | PolicySet result |
|---|---|---|---|
| `device_entity` (any role) | Deny | Deny | **Deny** |
| `visitor_guest` (any role) | Deny | Deny | **Deny** |
| `emergency_response_officer` (non-device, non-visitor) | Permit | Deny | **Permit** |
| `security_supervisor` (non-device, non-visitor) | Deny | Permit | **Permit** |
| Any other subject | Deny | Deny | **Deny** |

**Completeness:** `permit-overrides` returns Permit if any Permit, otherwise Deny. Both sub-policies always return Permit or Deny. No NotApplicable is possible.

### Conflicts with Policy 01

P04 requires `security-level = lockdown`. P01's rule 1 (`deny-lockdown`) fires for all requests in P04's scope → P01 always returns **Deny** during lockdown.

**Conflict (e) — `emergency_response_officer` unlocks door during lockdown:**
```
subject.role = emergency_response_officer
subject.type = administrator
resource.type = smart_lock
action-id = unlock_door
security-level = lockdown
device-trust-level = high_trust
occupancy = 5
capacity = 50
```
- **P01**: rule 1 `deny-lockdown` → **Deny**
- **P04**: Sub-A Permit (non-device, non-visitor emergency) → **Permit**

### Conflicts with PolicySet 02

Requires `restricted_area` + `lockdown` simultaneously.

**Conflict (f) — `security_guard` unlocks door in restricted area during lockdown:**
```
subject.role = security_guard
subject.type = regular_user
resource.type = smart_lock
action-id = unlock_door
physical-location = restricted_area
security-level = lockdown
device-trust-level = high_trust
occupancy = 5
capacity = 50
```
- **P02**: Sub-A Permit (`security_guard`) → **Permit**
- **P04**: Sub-A Deny (not device/visitor, not emergency → deny-default), Sub-B Deny → **Deny**

**Conflict (g) — `emergency_response_officer` unlocks door in restricted area during lockdown:**
```
subject.role = emergency_response_officer
subject.type = administrator
resource.type = smart_lock
action-id = unlock_door
physical-location = restricted_area
security-level = lockdown
device-trust-level = high_trust
occupancy = 5
capacity = 50
```
- **P02**: Sub-A Deny, Sub-B deny-default → **Deny**
- **P04**: Sub-A Permit (emergency) → **Permit**

### Conflicts with PolicySet 03

Requires `server_room_area` + `lockdown` simultaneously.

**Conflict (h) — `system_administrator` unlocks server-room door during lockdown (business hours):**
```
subject.role = system_administrator
subject.type = administrator
resource.type = smart_lock
action-id = unlock_door
physical-location = server_room_area
security-level = lockdown
device-trust-level = high_trust
current-time = 10:00:00
occupancy = 5
capacity = 50
```
- **P03**: Sub-A Permit (business hours), Sub-B Permit (admin) → **Permit**
- **P04**: Sub-A Deny (not emergency → deny-default), Sub-B Deny → **Deny**

**Conflict (i) — `emergency_response_officer` unlocks server-room door during lockdown (business hours):**
```
subject.role = emergency_response_officer
subject.type = administrator
resource.type = smart_lock
action-id = unlock_door
physical-location = server_room_area
security-level = lockdown
device-trust-level = high_trust
current-time = 10:00:00
occupancy = 5
capacity = 50
```
- **P03**: Sub-A Permit (business hours), Sub-B Deny (not admin/ict/building_admin) → **Deny**
- **P04**: Sub-A Permit (emergency) → **Permit**