from typing import List, Tuple
from .models import User, Document, SecurityLevel


class RBACEngine:

    def __init__(self):
        self.access_log: List[dict] = []

    def check_access(self, user: User, document: Document) -> Tuple[bool, str]:
        permission = user.role.permission

        if not permission.security_clearance >= document.security_level:
            reason = (
                f"Access denied: User clearance '{permission.security_clearance.value}' "
                f"insufficient for document level '{document.security_level.value}'"
            )
            self._log_access(user, document, False, reason)
            return False, reason

        if document.department not in permission.departments and "all" not in permission.departments:
            reason = (
                f"Access denied: User department access {permission.departments} "
                f"does not include document department '{document.department}'"
            )
            self._log_access(user, document, False, reason)
            return False, reason

        if document.contains_pii and not permission.can_access_pii:
            reason = "Access denied: Document contains PII and user lacks PII access permission"
            self._log_access(user, document, False, reason)
            return False, reason

        if document.contains_financial and not permission.can_access_financial:
            reason = "Access denied: Document contains financial data and user lacks financial access permission"
            self._log_access(user, document, False, reason)
            return False, reason

        if document.source_type not in permission.data_sources and "all" not in permission.data_sources:
            reason = (
                f"Access denied: User cannot access '{document.source_type}' data source"
            )
            self._log_access(user, document, False, reason)
            return False, reason

        reason = "Access granted"
        self._log_access(user, document, True, reason)
        return True, reason

    def filter_documents(self, user: User, documents: List[Document]) -> List[Document]:
        accessible = []
        for doc in documents:
            allowed, _ = self.check_access(user, doc)
            if allowed:
                accessible.append(doc)
        return accessible

    def _log_access(self, user: User, document: Document, granted: bool, reason: str):
        self.access_log.append({
            "user_id": user.user_id,
            "user_name": user.name,
            "role": user.role.name,
            "document_id": document.doc_id,
            "document_title": document.title,
            "granted": granted,
            "reason": reason,
        })

    def get_audit_log(self) -> List[dict]:
        return self.access_log

    def get_user_accessible_sources(self, user: User) -> dict:
        perm = user.role.permission
        return {
            "user": user.name,
            "role": user.role.name,
            "clearance": perm.security_clearance.value,
            "departments": perm.departments,
            "data_sources": perm.data_sources,
            "pii_access": perm.can_access_pii,
            "financial_access": perm.can_access_financial,
        }
