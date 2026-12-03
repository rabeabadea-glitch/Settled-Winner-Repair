# Dataset – Conflict Policies (Difficulty: Easy)

This document describes the 4 XACML v3 policies in the dataset affected by **inter-policy conflict** issues at the easy difficulty level. A conflict exists when two independent policies, evaluated against the same access request, return opposite decisions: one returns **Permit** and the other returns **Deny**. All conflicts are inter-policy.

All four policies govern the same action (`open_room`) on the same resource type (`meeting_room`). Their targets overlap, in some cases identically, in others via subset containment, producing conflicts across **five out of six** possible policy pairs.

| Policy | Target scope | Combining algorithm | Permitted roles / types | Denied roles / types |
|---|---|---|---|---|
| `conflict:easy:01` | `meeting_room` + `open_room` | `deny-unless-permit` | `employee_staff`, `graduate_student` | all others (implicit) |
| `conflict:easy:02` | `meeting_room` + `open_room` + `conference` | `permit-overrides` | `delegated_guest`, `event_attendee` | `employee_staff` + catch-all |
| `conflict:easy:03` | `meeting_room` + `open_room` | `first-applicable` | `administrative_staff` | `visitor_guest` (type) + catch-all |
| `conflict:easy:04` | `meeting_room` + `open_room` + `exam_session` | `permit-unless-deny` | all others (implicit) | `visitor_guest` (type), `device_entity` (type) |

### Target containment

- **P01 ≡ P03**: identical targets — every request matched by one is matched by the other.
- **P02 ⊂ P01 and P02 ⊂ P03**: P02 adds `special-event = conference`; every P02 request is also matched by P01 and P03.
- **P04 ⊂ P01 and P04 ⊂ P03**: P04 adds `special-event = exam_session`; every P04 request is also matched by P01 and P03.
- **P02 ∩ P04 = ∅**: P02 requires `conference`, P04 requires `exam_session`; since `special-event` is single-valued, no request can match both targets simultaneously.

---

## Policy 01 — `urn:domain:university-smart-building:policy:conflict:easy:01`

**File:** `policy_conflict_easy_01.xml`

### Description

General meeting-room opening policy. Grants `open_room` access to subjects with role `employee_staff` (via Rule Target) and to subjects with role `graduate_student` (via Condition). The `deny-unless-permit` algorithm ensures that any subject whose role does not match either Permit rule receives an implicit **Deny**.

**Rules:**

| Rule | Effect | Matching mechanism | Condition |
|---|---|---|---|
| `permit-employee-open` | Permit | Rule Target | `role = employee_staff` |
| `permit-graduate-open` | Permit | Condition (`Apply`) | `role = graduate_student` |

**Completeness:** The `deny-unless-permit` algorithm always returns either Permit or Deny. No request in target scope can produce NotApplicable.

---

## Policy 02 — `urn:domain:university-smart-building:policy:conflict:easy:02`

**File:** `policy_conflict_easy_02.xml`
**Rule-combining algorithm:** `permit-overrides`

### Description

Conference-specific meeting-room policy. During a `conference` special event, permits `delegated_guest` (via Rule Target) and `event_attendee` (via Condition) to open meeting rooms. It explicitly denies `employee_staff` (via Condition) to keep conference rooms available for event participants. A catch-all Deny rule covers all remaining subjects. The `permit-overrides` algorithm ensures that if any Permit rule fires it overrides concurrent Deny results.

**Rules:**

| Rule | Effect | Matching mechanism | Condition |
|---|---|---|---|
| `permit-delegated-guest-conference` | Permit | Rule Target | `role = delegated_guest` |
| `permit-event-attendee-conference` | Permit | Condition (`Apply`) | `role = event_attendee` |
| `deny-employee-conference` | Deny | Condition (`Apply`) | `role = employee_staff` |
| `deny-default` | Deny | — (unconditional) | any subject |

**Completeness:** The unconditional `deny-default` rule guarantees at least one Deny rule always fires. Combined with `permit-overrides`, every request produces either Permit or Deny. No NotApplicable is possible.

### Conflicts with Policy 01

Since P02's target is a subset of P01's target, every request in P02's scope is also evaluated by P01.

**Conflict (a) — `delegated_guest` opens a meeting room during a conference:**
```
subject.role = delegated_guest
subject.type = regular_user
resource.type = meeting_room
action-id = open_room
special-event = conference
```

- **P01**: nothing fires → **Deny**
- **P02**: `permit-delegated-guest-conference` fires → **Permit**

**Conflict (b) — `graduate_student` opens a meeting room during a conference:**
```
subject.role = graduate_student
subject.type = regular_user
resource.type = meeting_room
action-id = open_room
special-event = conference
```

- **P01**: `permit-graduate-open` fires → **Permit**
- **P02**: only `deny-default` fires; no Permit fires → **Deny**

Both conflicts arise because P01 broadly permits roles without considering the environmental context, while P02 restricts access during conferences.

---

## Policy 03 — `urn:domain:university-smart-building:policy:conflict:easy:03`

**File:** `policy_conflict_easy_03.xml`
**Rule-combining algorithm:** `first-applicable`

### Description

Meeting-room security policy. Permits `administrative_staff` to open meeting rooms (via Condition, evaluated first). If the subject is not `administrative_staff`, checks whether the subject's type is `visitor_guest` (via Rule Target); if so, **Deny**. All remaining subjects are denied by a catch-all rule.

**Rules:**

| Rule | Effect | Matching mechanism | Condition |
|---|---|---|---|
| `permit-admin-open` | Permit | Condition (`Apply`) | `role = administrative_staff` |
| `deny-visitor-guest` | Deny | Rule Target | `subject-type = visitor_guest` |
| `deny-default` | Deny | — (unconditional) | any subject |

**Completeness:** The `first-applicable` algorithm returns the effect of the first matching rule. The unconditional `deny-default` ensures at least one rule always matches. No NotApplicable is possible.

### Conflicts with Policy 01

P01 and P03 have identical targets, so they are both evaluated for every `meeting_room` + `open_room` request.

**Conflict (c) — `employee_staff` opens a meeting room:**
```
subject.role = employee_staff
subject.type = regular_user
resource.type = meeting_room
action-id = open_room
```

- **P01**: `permit-employee-open` fires → **Permit**
- **P03**: `permit-admin-open` does not fire (`role ≠ administrative_staff`), `deny-visitor-guest` does not fire (`type ≠ visitor_guest`), `deny-default` fires → **Deny**

### Conflicts with Policy 02

P02's target is a subset of P03's target; both are evaluated when `special-event = conference`.

**Conflict (d) — `delegated_guest` opens a meeting room during a conference:**
```
subject.role = delegated_guest
subject.type = visitor_guest
resource.type = meeting_room
action-id = open_room
special-event = conference
```

- **P02**: `permit-delegated-guest-conference` fires → **Permit** (overrides `deny-default`)
- **P03**: `permit-admin-open` does not fire, `deny-visitor-guest` fires (`type = visitor_guest`) → **Deny**

**Conflict (e) — `administrative_staff` opens a meeting room during a conference:**
```
subject.role = administrative_staff
subject.type = regular_user
resource.type = meeting_room
action-id = open_room
special-event = conference
```

- **P02**: `default-deny` fires → **Deny**
- **P03**: `permit-admin-open` fires → **Permit**

Both conflicts are rooted in a **role-vs-type granularity mismatch**: P03 uses the coarse `subject-type = visitor_guest` to deny the entire visitor macro-category, while P02 uses finer-grained role attributes to selectively permit specific visitor roles during conferences.

---

## Policy 04 — `urn:domain:university-smart-building:policy:conflict:easy:04`

**File:** `policy_conflict_easy_04.xml`

### Description

Exam-session meeting-room policy. During an `exam_session` special event, denies `visitor_guest` subjects (via Rule Target) and `device_entity` subjects (via Condition) from opening meeting rooms. All other subjects are implicitly permitted by the `permit-unless-deny` algorithm, allowing students and staff to use meeting rooms as study or exam spaces.

**Rules:**

| Rule | Effect | Matching mechanism | Condition |
|---|---|---|---|
| `deny-visitor-exam` | Deny | Rule Target | `subject-type = visitor_guest` |
| `deny-device-exam` | Deny | Condition (`Apply`) | `subject-type = device_entity` |

**Completeness:** The `permit-unless-deny` algorithm always returns either Deny (if at least one Deny rule fires) or Permit (otherwise). No request in target scope can produce NotApplicable.

### Conflicts with Policy 01

P04's target is a subset of P01's target; both are evaluated when `special-event = exam_session`.

**Conflict (f) — `administrative_staff` opens a meeting room during an exam session:**
```
subject.role = (absent)
subject.type = (absent)
resource.type = meeting_room
action-id = open_room
special-event = exam_session
```

- **P01**: neither Permit rule fires → **Deny** (deny-unless-permit)
- **P04**: no Deny rule fires (`type ≠ visitor_guest`, `type ≠ device_entity`) → **Permit** (permit-unless-deny)

This conflict arises because P01 uses a **closed permit list** (only `employee_staff` and `graduate_student`), while P04 uses an **open permit model** (everyone except explicitly denied types). Any subject that falls outside P01's permit list but also outside P04's deny list triggers the conflict.

### Conflicts with Policy 03

P04's target is a subset of P03's target; both are evaluated when `special-event = exam_session`.

**Conflict (g) — `building_administrator` opens a meeting room during an exam session:**
```
subject.role = building_administrator
subject.type = administrator
resource.type = meeting_room
action-id = open_room
special-event = exam_session
```

- **P03**: `permit-admin-open` does not fire, `deny-visitor-guest` does not fire, `deny-default` fires → **Deny**
- **P04**: no Deny rule fires → **Permit**

These conflicts arise because P03 uses a **closed permit list** (only `administrative_staff`) while P04 implicitly permits all non-visitor, non-device subjects.