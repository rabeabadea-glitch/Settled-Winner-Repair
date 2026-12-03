# Dataset – Completeness Policies (Difficulty: Easy)

This document describes the 4 XACML v3 policies in the dataset, all affected by **completeness** issues at the easy difficulty level. For each policy, the document covers: its purpose, the rules it contains, and a precise explanation of the coverage gap that causes `NotApplicable` to be returned.

## Policy 01 — `urn:domain:university-smart-building:policy:completeness:easy:01`

**File:** `policy_completeness_easy_01.xml`

### Description

The policy manages access to resources of type `lab`. It grants subjects with role `phd_student` the ability to reserve a laboratory (`reserve_lab`), while denying the same action to all other subjects via a default Deny rule (also scoped to the `reserve_lab` action).

**Rules:**

| Rule | Effect | Condition |
|------|--------|-----------|
| `permit-phd-reserve` | Permit | `action-id = reserve_lab` AND `role = phd_student` |
| `deny-default` | Deny | `action-id = reserve_lab` (any subject) |

### Completeness Issue

The **policy target** is generic (it matches all resources of type `lab`), but both internal rules restrict their own target to the action `reserve_lab`. The action `enter_lab`, representing physical access to the laboratory, is not covered by any rule. A request such as:

```
subject.role = phd_student
resource.type = lab
action-id = enter_lab
```

matches the policy target (the resource is a lab), but does not match any rule (none has `action-id = enter_lab` in its target). The `deny-overrides` combining algorithm with zero applicable rules returns **NotApplicable**, leaving the behaviour for physical lab entry completely undefined for any subject.

---

## Policy 02 — `urn:domain:university-smart-building:policy:completeness:easy:02`

**File:** `policy_completeness_easy_02.xml`

### Description

The policy manages printer usage (`use_printer`). It permits administrative staff (`administrative_staff`) to use the printer during office hours (`office_hours`).

**Rules:**

| Rule | Effect | Condition |
|------|--------|-----------|
| `permit-admin-office-hours` | Permit | `role = administrative_staff` AND `time-calendar = office_hours` |

### Completeness Issue

The only rule explicitly filters on `time-calendar = office_hours`. All other values of the `subject` or `time-calendar` attribute (`week_only`, `weekend_only`, `during_lecture`, `exam_week`) are not handled by any rule. For example, the request:

```
subject.role = administrator
action-id = use_printer
environment.time-calendar = week_only
```

matches the policy target (the action is `use_printer`), but no rules have `time-calendar = week_only` in its target. No rule is applicable and again the combining algorithm returns **NotApplicable**. Printer usage for different subjects or outside `office_hours` is therefore completely uncovered.

---

## Policy 03 — `urn:domain:university-smart-building:policy:completeness:easy:03`

**File:** `policy_completeness_easy_03.xml`

### Description

The policy controls the opening of a classroom (`open_room` on a `classroom` resource). Two macro-categories of subjects are covered: `administrator` (always authorised) and `regular_user` (authorised only during `during_lecture`, denied otherwise). The policy uses the `permit-overrides` combining algorithm.

**Rules:**

| Rule | Effect | Condition |
|------|--------|-----------|
| `permit-administrator` | Permit | `subject.type = administrator` |
| `permit-regular-user-lecture` | Permit | `subject.type = regular_user` AND `time-calendar = during_lecture` |
| `deny-regular-user-non-lecture` | Deny | `subject.type = regular_user` |

### Completeness Issue

The closed domain of `subject:type` has four values: `administrator`, `regular_user`, `visitor_guest`, `device_entity`. The policy only explicitly handles the first two. Any request from a subject with `subject.type = visitor_guest` or `subject.type = device_entity`, for example:

```
subject.type = visitor_guest
resource.type = classroom
action-id = open_room
```

matches the policy target, but none of the three rules applies (all require `administrator` or `regular_user`). The result is **NotApplicable** for both uncovered subject types. It is left undefined whether a guest or an IoT device should be explicitly denied or permitted to open a classroom.

---

## Policy 04 — `urn:domain:university-smart-building:policy:completeness:easy:04`

**File:** `policy_completeness_easy_04.xml`

### Description

The policy manages temperature adjustment (`adjust_temperature`) on HVAC systems. It permits the operation for `energy_manager` subjects (unconditionally) and for `iot_building_systems_staff` (only when the device context is `hvac_on`).

**Rules:**

| Rule | Effect | Condition |
|------|--------|-----------|
| `permit-energy-manager` | Permit | `role = energy_manager` |
| `permit-iot-staff-hvac-on` | Permit | `role = iot_building_systems_staff` AND `device-context = hvac_on` |

### Completeness Issue

The policy target restricts applicability to requests where `resource.type = HVAC` and `action-id = adjust_temperature`. In this policy, a completeness issue arises for subjects whose `role` is neither `energy_manager` nor `iot_building_systems_staff`, or for `iot_building_systems_staff` when `device-context != hvac_on`. In these cases, for example:

```
subject.role = administrator
resource.type = HVAC
action-id = adjust_temperature
environment.device_context = hvac_on
```

matches the policy target, but none of the rules are applicable, leading to a final decision of **NotApplicable** under the `first-applicable` combining algorithm.