# Historical reports and superseded evidence
# التقارير التاريخية والأدلة المستبدلة

This policy covers the historical reports accumulated during earlier LabReceiptSystem and platform experiments.

## Interpretation rules

1. A historical report is not a current BLS-Track certification.
2. A report without an exact commit SHA, reproducible test command, environment description and reviewer is descriptive evidence only.
3. Words such as FINAL, CERTIFIED, PRODUCTION, ULTIMATE or COMPLETE in a filename do not establish approval.
4. Legacy desktop results must not be attributed to the current Vue/FastAPI/PostgreSQL BLS-Track implementation.
5. Current implementation truth is recorded in [BLS-Track current release status](../BLS_TRACK_CURRENT_RELEASE_STATUS.md). Operational constraints are recorded in [BLS operations](../BLS_TRACK_OPERATIONS.md).

## Historical report families retained at repository root

The following files remain at their existing paths for backward compatibility until inbound Markdown links and external references are audited. They must not be used as current BLS-Track release evidence.

### Audit, security and code quality
- adversarial_security_report.md
- api_contract_report.md
- architecture_recertification_report.md
- auth_timestamp_fix_report.md
- code_quality_risk_report_2026-07-06.md
- critical_findings_closure_report.md
- evidence_validation_report.md
- fix_verification_report.md
- forensic_source_audit_report.md
- high_findings_closure_report.md
- rbac_production_certification_report.md
- rbac_regression_report.md
- security_revalidation_report.md

### CI, tests and coverage
- baseline_certification_v6.md
- build_diagnostic_report.md
- ci_failure_root_cause_report.md
- ci_recovery_report.md
- coverage_gap_report.md
- coverage_gap_report_v5.md
- coverage_truth_report.md
- database_resilience_report.md
- dependency_injection_report.md
- devops_certification_report.md
- final_ci_certification_report.md
- full_revalidation_report.md
- github_actions_parity_report.md
- quality_report.md

### Operations, deployment and recovery
- deployment_checklist.md
- disaster_recovery_report.md
- field_readiness_report.md
- government_deployment_report.md
- low_spec_hardware_certification_report.md
- low_spec_operational_report.md
- observability_report.md
- operational_command_center_report.md
- operational_excellence_report.md
- operational_hardening_report.md
- operational_intelligence_validation_report.md
- operational_readiness_report.md
- operational_simulation_report.md
- organization_deployment_readiness_report.md
- organization_readiness_report.md
- pilot_deployment_report.md
- pilot_operational_readiness_report.md
- pilot_performance_report.md
- pilot_user_feedback_report.md
- post_deployment_validation_report.md
- production_deployment_report.md
- production_hardening_roadmap.md
- production_monitoring_report.md
- production_readiness_audit.md
- production_validation_report.md
- recovery_fix_report.md
- recovery_regression_report.md
- recovery_root_cause_report.md
- recovery_service_root_cause_report.md
- rollback_checklist.md
- uat_report.md

### Certification, scale and future architecture
- chain_of_custody_certification_report.md
- chain_of_custody_validation_report.md
- chaos_engineering_report.md
- executive_release_review.md
- final_certification_report.md
- final_evolution_report.md
- final_production_certification_report.md
- final_production_readiness_report.md
- final_quality_gate_report.md
- final_release_checklist.md
- forensic_release_review_v4.md
- future_ecosystem_report.md
- future_expansion_readiness_report.md
- mobile_expansion_validation_report.md
- mobile_readiness_report.md
- national_laboratory_readiness_report.md
- performance_certification_report.md
- predictive_accuracy_report.md
- predictive_intelligence_report.md
- release_approval_package.md
- release_blocker_report.md
- release_candidate_promotion_report.md
- release_gate_validation_report.md
- release_readiness_report.md
- release_report.md
- release_tag_preparation_report.md
- repository_standardization_report.md
- scale_certification_report.md
- self_healing_certification_report.md
- self_healing_validation_report.md
- service_boundary_report.md
- stability_certification_report.md
- stakeholder_approval_report.md
- stress_test_report.md
- sync_production_certification_report.md
- ultimate_certification_report.md
- ux_certification_report.md
- v14_final_summary.md

## Migration rule

For each future archive move:
- Verify the source blob and target path.
- Preserve original content and commit history where practical.
- Search and update all internal Markdown links in the same PR.
- Leave a compatibility pointer at the old path only if external links are known to be in use.
- Re-run Markdown link checks and documentation lint.
- Do not change or delete historical evidence to make current status appear better.
