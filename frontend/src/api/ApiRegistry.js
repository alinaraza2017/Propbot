import { AuditApi } from "@/api/AuditApi";
import { AuthApi } from "@/api/AuthApi";
import { OrganisationApi } from "@/api/OrganisationApi";
import { UserApi } from "@/api/UserApi";

/** Creates one instance of every resource API bound to the same in-memory session. */
export class ApiRegistry {
  /** @param {{ token: () => string|null, onUnauthorized: () => void }} session */
  constructor(session) {
    this.auth = new AuthApi(session);
    this.organisations = new OrganisationApi(session);
    this.users = new UserApi(session);
    this.audit = new AuditApi(session);
  }
}
