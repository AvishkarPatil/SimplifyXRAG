from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


class SecurityLevel(Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"

    def __ge__(self, other):
        order = [self.PUBLIC, self.INTERNAL, self.CONFIDENTIAL, self.RESTRICTED]
        return order.index(self) >= order.index(other)

    def __gt__(self, other):
        order = [self.PUBLIC, self.INTERNAL, self.CONFIDENTIAL, self.RESTRICTED]
        return order.index(self) > order.index(other)

    def __le__(self, other):
        order = [self.PUBLIC, self.INTERNAL, self.CONFIDENTIAL, self.RESTRICTED]
        return order.index(self) <= order.index(other)

    def __lt__(self, other):
        order = [self.PUBLIC, self.INTERNAL, self.CONFIDENTIAL, self.RESTRICTED]
        return order.index(self) < order.index(other)


@dataclass
class Permission:
    departments: List[str]
    security_clearance: SecurityLevel
    data_sources: List[str]
    can_access_pii: bool = False
    can_access_financial: bool = False


@dataclass
class Role:
    name: str
    description: str
    permission: Permission


@dataclass
class User:
    user_id: str
    name: str
    email: str
    department: str
    role: Role


@dataclass
class Document:
    doc_id: str
    title: str
    source_type: str
    department: str
    security_level: SecurityLevel
    contains_pii: bool = False
    contains_financial: bool = False
    tags: List[str] = field(default_factory=list)
    content: str = ""
    chunk_id: Optional[str] = None
