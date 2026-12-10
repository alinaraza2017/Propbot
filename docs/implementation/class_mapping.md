# Class mapping (design → code)

Designed classes and operations (Table 3.5, Figures 3.22–3.26) and where they live.

| Designed class.operation | File | Python |
|---|---|---|
| Organisation | `backend/app/domain/organisation.py` | `Organisation` |
| User | `backend/app/domain/user.py` | `User` |
| User.invite() | `backend/app/domain/user.py` | `User.invite()` |
| User.activate() | `backend/app/domain/user.py` | `User.activate()` (token check in the service) |
| User.deactivate() | `backend/app/domain/user.py` | `User.deactivate()` |
| User.hasPermission() | `backend/app/domain/user.py` | `User.has_permission()` |
| Role | `backend/app/domain/role.py` | `Role` |
| Project.setStatus() | `backend/app/domain/project.py` | `Project.set_status()` |
| Project.setClosingDate() | `backend/app/domain/project.py` | `Project.set_closing_date()` |
| RFPDocument | `backend/app/domain/rfp_document.py` | `RFPDocument` |
| RFPSection.relabel() | `backend/app/domain/rfp_section.py` | `RFPSection.relabel()` |
| ExtractedEntity | `backend/app/domain/extracted_entity.py` | `ExtractedEntity` |
| Requirement.accept()/edit()/mergeInto()/reject()/toConstraint() | `backend/app/domain/requirement.py` | `Requirement.accept()` … `to_constraint()` |
| Constraint.normalise()/evaluate() | `backend/app/domain/constraint.py` | `Constraint.normalise()`, `Constraint.evaluate()` |
| ChecklistItem.markCollected()/setMandatory() | `backend/app/domain/checklist_item.py` | `ChecklistItem.mark_collected()`, `set_mandatory()` |
| ProposedModel.getSpecification() | `backend/app/domain/proposed_model.py` | `ProposedModel.get_specification()` |
| Specification.confirm()/valueOf() | `backend/app/domain/specification.py` | `Specification.confirm()`, `value_of()` |
| ComplianceMatrix.percentage() | `backend/app/domain/compliance_matrix.py` | `ComplianceMatrix.percentage()` |
| ComplianceRow.rateByRule()/rateByEvidence()/override() | `backend/app/domain/compliance_row.py` | `rate_by_rule()`, `rate_by_evidence()`, `override()` |
| AuditLog.record() | `backend/app/domain/audit_log.py` | `AuditLog.record()` |
| LLMClient.extractJson() | `backend/app/ai/llm_client.py` | `LLMClient.extract_json()` |
| EmbeddingClient.embed() | `backend/app/ai/embedding_client.py` | `EmbeddingClient.embed()` |
| VectorStore.createCollection() | `backend/app/infrastructure/vector_store.py` | `VectorStore.create_collection()` |
| Organisation.createWorkspace() | `backend/app/services/organisation_service.py` | `OrganisationService.create_workspace()` (I/O: vault root, collection, invitation – Figure 3.45) |
| Organisation.countActiveUsers() | `backend/app/infrastructure/repositories/organisation_repository.py` | `OrganisationRepository.list_summaries()` (aggregate query) |
| User.authenticate() | `backend/app/services/auth_service.py` | `AuthService.login()` (password, lockout) and `AuthService.authenticate()` (token version, is_active) |
| User (lockout state) | `backend/app/domain/user.py` | `User.register_failed_login()`, `register_successful_login()`, `is_locked()` |
| AuditLog.filter() | `backend/app/services/audit_service.py` | `AuditService.filter()` → `AuditLogRepository.filter()` |
| AuditLog.exportCsv() | `backend/app/services/audit_service.py` | `AuditService.export_csv()` |
| FileVault.save()/createFolders()/createRoot() | `backend/app/infrastructure/file_vault.py` | `FileVault.save()`, `create_folders()`, `create_root()` (no `delete()`: nothing is deleted in Phase 1) |
| MalwareScanner.scan() | `backend/app/infrastructure/malware_scanner.py` | `MalwareScanner.scan()` (clamd INSTREAM) |
| NotificationService.email() | `backend/app/infrastructure/notification_service.py` | `NotificationService.email()` (push is Phase 2) |
| RBAC middleware (Section 3.2 API & Security layer) | `backend/app/security/access_policy.py`, `backend/app/api/dependencies.py` | `AccessPolicy.require()`, `require(permission)` dependency |
| JWT service | `backend/app/security/jwt_service.py` | `JwtService.issue()`, `verify()` |
| Password hasher | `backend/app/security/password_hasher.py` | `PasswordHasher.hash()`, `verify()` (bcrypt) |
| Rate limiter | `backend/app/security/rate_limiter.py` | `RateLimiter.hit()` |
| Upload validator | `backend/app/security/upload_validator.py` | `UploadValidator.validate()` (size, `FileSignature.detect()`, scan) |
| Org-scoped data access (FR-12.2) | `backend/app/infrastructure/repositories/org_scoped_repository.py` | `OrgScopedRepository._select()` adds `org_id` to every query |
| Project.createVaultFolders() | `backend/app/infrastructure/file_vault.py` | `FileVault.create_folders()` (called by the upload use case) |
| Project.search() | `backend/app/infrastructure/repositories/project_repository.py` | `ProjectRepository.search()`, `refresh_search_vector()`; service `ProjectService.search()` |
| Project.setStatus() (with audit) | `backend/app/services/project_service.py` | `ProjectService.set_status()` → `Project.set_status()` |
| AuditLog timeline (FR-15.6) | `backend/app/services/project_service.py` | `ProjectService.timeline()` → `AuditLogRepository.timeline()` |
| Vault browsing (Figure 3.16) | `backend/app/services/vault_service.py` | `VaultService.folders()`, `files()`, `read()` |
| RFPDocument.validate() | `backend/app/services/rfp_upload_service.py` | `RfpUploadService.upload()` → `UploadValidator.validate()` |
| RFPDocument.extractText() | `backend/app/ai/document_text_extractor.py` | `DocumentTextExtractor.extract()` |
| RFPDocument.detectClientFormat() | `backend/app/ai/client_format_detector.py` | `ClientFormatDetector.detect()` |
| RFPDocument.detectDeliveryScope() | `backend/app/ai/delivery_scope_detector.py` | `DeliveryScopeDetector.detect()` |
| RFPDocument.extractRequirements() | `backend/app/ai/requirement_extractor.py` | `RequirementExtractor.extract()` |
| RFPDocument.extractClosingDate() | `backend/app/ai/closing_date_extractor.py` | `ClosingDateExtractor.extract()` |
| RFPDocument state machine (Figure 3.49) | `backend/app/domain/rfp_document.py` | `start_parsing()`, `mark_classified()`, `mark_extracted()`, `mark_failed()` |
| RFPSection creation (loop of Figure 3.27) | `backend/app/ai/section_splitter.py`, `backend/app/services/rfp_parsing_service.py` | `SectionSplitter.split()`, `RfpParsingService._store_sections()` |
| SectionClassifier.classify() | `backend/app/ai/section_classifier.py` | `SectionClassifier.classify()` |
| EntityExtractor.extractEntities() | `backend/app/ai/entity_extractor.py` | `EntityExtractor.extract_entities()` (+ `SpacyPipelineFactory`) |
| RFPSection.relabel() | `backend/app/domain/rfp_section.py`, `backend/app/services/rfp_analysis_service.py` | `RFPSection.relabel()`, `RfpAnalysisService.relabel()` |
| Project.setClosingDate() | `backend/app/domain/project.py`, `backend/app/services/rfp_analysis_service.py` | `Project.set_closing_date()`, `RfpAnalysisService.set_closing_date()` |
| Requirement.accept()/edit()/mergeInto()/reject() (with audit) | `backend/app/services/rfp_analysis_service.py` | `RfpAnalysisService.decide()`, `edit()`, `merge()` |
| LangGraph pipeline | `backend/app/ai/rfp_analysis_pipeline.py` | `RfpAnalysisPipeline.classify_document()` (stage 1), `extract_details()` (stage 2, inside `EntityExtractor.shared_parses()`), `warm_up()` (model preload at start-up, I89) |
| Upload RFP use case (Figure 3.27) | `backend/app/services/rfp_upload_service.py`, `backend/app/services/rfp_parsing_service.py` | `RfpUploadService.upload()`, `RfpParsingService.parse()` |
| Rule files (OPS-5) | `backend/app/infrastructure/rule_config.py` | `RuleConfig` |
| Project.generateChecklist() (Figure 3.28) | `backend/app/services/checklist_service.py` | `ChecklistService.generate()` |
| Checklist extraction (D11) | `backend/app/ai/checklist_extractor.py` | `ChecklistExtractor.extract()`, `chunks()` |
| ChecklistItem.create() | `backend/app/domain/checklist_item.py` | `ChecklistItem.create()` |
| ChecklistItem.markCollected() | `backend/app/domain/checklist_item.py`, `backend/app/services/checklist_service.py` | `ChecklistItem.mark_collected()`, `ChecklistService.collect()` |
| ChecklistItem mandatory change (FR-2.2) | `backend/app/domain/checklist_item.py`, `backend/app/services/checklist_service.py` | `ChecklistItem.set_mandatory()`, `ChecklistService.set_mandatory()` |
| Custom checklist item (FR-2.7) | `backend/app/services/checklist_service.py` | `ChecklistService.add_custom()` |
| Upload rejection audit (SEC-9, FR-15.1) | `backend/app/services/audited_upload_validator.py` | `AuditedUploadValidator.validate()` |
| Specification.loadFromDatabase() | `backend/app/services/specification_service.py`, `backend/app/services/specification_import_service.py` | `SpecificationService.add_model()`, `SpecificationImportService.import_records()` |
| Specification.extractFromDatasheet(file) | `backend/app/ai/datasheet_parameter_extractor.py`, `backend/app/services/specification_service.py` | `DatasheetParameterExtractor.extract()`, `SpecificationService.upload_datasheet()` |
| Specification.confirm(user) | `backend/app/domain/specification.py`, `backend/app/services/specification_service.py` | `Specification.confirm()`, `confirm_parameter()`, `SpecificationService.confirm()` |
| Specification.valueOf() | `backend/app/domain/specification.py` | `Specification.value_of()` |
| ComplianceMatrix.run() (Figures 3.30, 3.31) | `backend/app/services/compliance_service.py` | `ComplianceService.run()` |
| ComplianceMatrix.percentage(model) | `backend/app/domain/compliance_matrix.py` | `ComplianceMatrix.percentage()` |
| ComplianceMatrix.proposedEquipment() | `backend/app/infrastructure/repositories/compliance_matrix_repository.py` | `ComplianceMatrixRepository.models()` |
| ComplianceMatrix.exportXlsx() | `backend/app/services/compliance_export_service.py`, `backend/app/infrastructure/document_exporter.py` | `ComplianceExportService.export()`, `DocumentExporter.compliance_matrix()` |
| ComplianceRow.rateByRule() | `backend/app/domain/compliance_row.py` | `ComplianceRow.rate_by_rule()` |
| ComplianceRow.rateByEvidence() | `backend/app/domain/compliance_row.py`, `backend/app/ai/evidence_matcher.py` | `ComplianceRow.rate_by_evidence()`, `EvidenceMatcher.match()` |
| ComplianceRow.override() | `backend/app/domain/compliance_row.py`, `backend/app/services/compliance_service.py` | `ComplianceRow.override()`, `ComplianceService.override()` |
| Constraint.evaluate() / normalise() | `backend/app/domain/constraint.py` | `Constraint.evaluate()`, `Constraint.normalise()` |
| EmbeddingClient.embed(texts) | `backend/app/ai/embedding_client.py` | `EmbeddingClient.embed()` |
| Reranker.rerank(query, passages) | `backend/app/ai/reranker.py` | `Reranker.score()` (batched pairs) |
| DocumentExporter | `backend/app/infrastructure/document_exporter.py` | `DocumentExporter.compliance_matrix()` |
| (OPS-3, not a designed class) token budget rule | `backend/app/domain/token_budget.py` | `TokenBudget.is_exhausted()`, `crosses_warning()`, `period_start()` |
| (OPS-3, not a designed class) token usage recording | `backend/app/services/ai_usage_service.py` | `AiUsageService.ensure_available()`, `record()` |
| RFPSection.classify() | `backend/app/ai/section_classifier.py`, `backend/app/services/rfp_parsing_service.py` | `SectionClassifier.classify()` (batched for all sections of a document); the result is stored on each `RFPSection` by `RfpParsingService` |
| RFPSection.extractEntities() | `backend/app/ai/entity_extractor.py`, `backend/app/ai/rfp_analysis_pipeline.py` | `EntityExtractor.extract_entities()` per technical section (stage 2) |
| EntityExtractor.modalVerbOf() | `backend/app/ai/entity_extractor.py` | `EntityExtractor.modal_verb_of()` (FR-2.2); `sentences_with_modal()` tags the sentences of a whole section from one parse (FR-1.10, I90) |

## Not built in Phase 1

These designed classes and operations belong to modules or requirements outside Phase 1, so no code exists for them (PROMPT scope; CLAUDE.md "no stubs"):
Task, Notification (send/markRead), Template, BOQTemplate, ResponsibilityTemplate, EvaluationSheet, ScoringCriterion, Proposal, ProposalSection, Review, KnowledgeDocument, KnowledgeChunk, BOQ, BOQLine, ResponsibilityMatrix, ResponsibilityRow, HLDDiagram, NetworkDevice, SubmissionPackage, SubmissionFile, ReadinessIssue, DiagramRenderer; `Project.generateTasks()`, `Project.getTraceability()` (FR-9.7), `Requirement.checkVagueOrDuplicate()` (FR-1.11), `LLMClient.generate()`, `VectorStore.upsert()/query()/delete()` (FR-9.4, Module 11), `NotificationService.push()` (Module 18), `DocumentExporter.toDocx()/toZip()` (Modules 6 and 10), `FileVault.delete()` (Phase 1 never deletes vault files, FR-9.2).

## Tooling outside the design (not designed classes)

| Purpose | Files |
|---|---|
| QUA-1–QUA-3 benchmark harness | `backend/evaluation/` – `EvaluationCli`, `SectionExporter`, `ClassificationEvaluation`, `ChecklistEvaluation`, `RuleRatingEvaluation`, `ClassificationMetrics`, `ChecklistMatcher`, `ChecklistMatch`, `ConfusionMatrixChart`, `LabelColumn`, `BenchmarkCsv`, `ResultsFolder`, `RunMetadata` |
| Benchmark data preparation (QUA-1–QUA-3 protocol) | `backend/evaluation/benchmark_data/` – `BenchmarkDataCli`, `BenchmarkSplitter`, `SplitFolderWriter`, `LabellingSectionExporter`, `LabelAgreement`, `AgreementCheck`, `SpecificationTable`, `SpecificationCitationCheck`, `VerifiedSpecificationExporter`, `ModelRfpMapper`, `EvaluationInputBuilder` |
| PER-4 load test | `backend/loadtest/` – `LoadTestCommand`, `AuthLoadTest`, `LoadTestOptions`, `LoadTestAccounts`, `LatencyReport`, `LatencySample` |
| Shared document-name key (FR-2.1, QUA-2) | `backend/app/domain/document_name.py` – `DocumentName.key()` |
| Project.generateTasks() (FR-17.1) | `backend/app/services/bid_task_generator.py` | `BidTaskGenerator.generate()` (due date from `TaskDueDatePolicy.checklist_item_due_date()`, `backend/app/domain/task_due_date_policy.py`) |
| Task.assignTo()/updateStatus()/isOverdue() (FR-17.2-17.4) | `backend/app/domain/task.py` | `Task.assign_to()`, `Task.update_status()`, `Task.is_overdue()`, plus `change_due_date()`, `mark_overdue()`, `mark_deadline_alerted()` |
| Task services (Figure 3.39) | `backend/app/services/task_service.py`, `task_deadline_check.py` | `TaskService`, `TaskDeadlineCheck.run()` (daily job, run by `backend/app/infrastructure/daily_job_runner.py` `DailyJobRunner`) |
| Notification.send()/markRead() (FR-17.4) | `backend/app/domain/notification.py` | `Notification.send()` (in-app record only), `Notification.mark_read()`; alert center `backend/app/services/alert_service.py` `AlertService` |
