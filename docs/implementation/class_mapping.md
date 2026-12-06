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
