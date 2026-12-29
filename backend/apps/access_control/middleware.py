from django.utils.deprecation import MiddlewareMixin

from apps.access_control.context import clear_tenant_context


class TenantContextMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if request.path.startswith("/api/health/"):
            return None
        clear_tenant_context()

    def process_response(self, request, response):
        if request.path.startswith("/api/health/"):
            return response
        clear_tenant_context()
        return response

    def process_exception(self, request, exception):
        if request.path.startswith("/api/health/"):
            return None
        clear_tenant_context()
