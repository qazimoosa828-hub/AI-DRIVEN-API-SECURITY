"""Registry of all OWASP API Security testing modules."""

from typing import Type
from app.security.base import BaseSecurityCheck
from app.security.bola import BOLAChecker
from app.security.authentication import AuthenticationChecker
from app.security.property_authorization import PropertyAuthorizationChecker
from app.security.resource_consumption import ResourceConsumptionChecker
from app.security.function_authorization import FunctionAuthorizationChecker
from app.security.business_flows import BusinessFlowsChecker
from app.security.ssrf import SSRFChecker
from app.security.misconfiguration import SecurityMisconfigurationChecker
from app.security.inventory import InventoryManagementChecker
from app.security.unsafe_consumption import UnsafeConsumptionChecker


class SecurityModuleRegistry:
    """Registry maintaining active OWASP API Security modules."""

    _MODULES: list[Type[BaseSecurityCheck]] = [
        BOLAChecker,
        AuthenticationChecker,
        PropertyAuthorizationChecker,
        ResourceConsumptionChecker,
        FunctionAuthorizationChecker,
        BusinessFlowsChecker,
        SSRFChecker,
        SecurityMisconfigurationChecker,
        InventoryManagementChecker,
        UnsafeConsumptionChecker,
    ]

    @classmethod
    def get_all_modules(cls) -> list[BaseSecurityCheck]:
        """Return instantiated instances of all registered security modules."""
        return [module_cls() for module_cls in cls._MODULES]

    @classmethod
    def get_modules_by_categories(cls, categories: list[str]) -> list[BaseSecurityCheck]:
        """Return modules filtered by OWASP category list (e.g. ['API1:2023', 'API2:2023'])."""
        if not categories:
            return cls.get_all_modules()

        normalized = [c.upper() for c in categories]
        instances = []
        for module_cls in cls._MODULES:
            inst = module_cls()
            # Match either API1:2023 or API1 or BOLA
            if any(norm in inst.category.upper() or norm in inst.name.upper() for norm in normalized):
                instances.append(inst)
        return instances or cls.get_all_modules()
