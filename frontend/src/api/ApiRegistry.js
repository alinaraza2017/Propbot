import { AuditApi } from "@/api/AuditApi";
import { AuthApi } from "@/api/AuthApi";
import { ChecklistApi } from "@/api/ChecklistApi";
import { ComplianceApi } from "@/api/ComplianceApi";
import { NotificationApi } from "@/api/NotificationApi";
import { OrganisationApi } from "@/api/OrganisationApi";
import { ProjectApi } from "@/api/ProjectApi";
import { RequirementApi } from "@/api/RequirementApi";
import { RfpApi } from "@/api/RfpApi";
import { TaskApi } from "@/api/TaskApi";
import { UserApi } from "@/api/UserApi";
import { VaultApi } from "@/api/VaultApi";

/** Creates one instance of every resource API bound to the same in-memory session. */
export class ApiRegistry {
  /** @param {{ token: () => string|null, onUnauthorized: () => void }} session */
  constructor(session) {
    this.auth = new AuthApi(session);
    this.organisations = new OrganisationApi(session);
    this.users = new UserApi(session);
    this.audit = new AuditApi(session);
    this.projects = new ProjectApi(session);
    this.vault = new VaultApi(session);
    this.rfp = new RfpApi(session);
    this.requirements = new RequirementApi(session);
    this.checklist = new ChecklistApi(session);
    this.compliance = new ComplianceApi(session);
    this.tasks = new TaskApi(session);
    this.notifications = new NotificationApi(session);
  }
}
