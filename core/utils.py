# list of app label required for different root user type
from django.db import connection
from django.db.models import Func
from oauth2_provider.scopes import BaseScopes, get_scopes_backend
from rest_framework import pagination
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class RoundTwoDecimalPlace(Func):
    function = "ROUND"
    template = "%(function)s(%(expressions)s::numeric, 2)"


class RestrictApplicationScopes(BaseScopes):
    def get_available_scopes(self, application=None, request=None, *args, **kwargs):
        # Get the available scopes from the wrapped backend, then filter them
        # based on the allowed_scopes of the application
        # scopes = self._wrapped.get_available_scopes(application, request, *args, **kwargs)
        # if application:
        #     scopes = [s for s in scopes if s in application.allowed_scopes]
        # return scopes
        if application.scope == "read-write":
            return ["read-write", "read", "write"]
        else:
            return ["read"]

    def get_default_scopes(self, application=None, request=None, *args, **kwargs):
        # Get the default scopes from the wrapped backend, then filter them
        # based on the allowed_scopes of the application
        # scopes = self._wrapped.get_default_scopes(application, request, *args, **kwargs)
        # if application:
        #     scopes = [s for s in scopes if s in application.allowed_scopes]
        if application.scope == "read-write":
            return ["read-write", "read", "write"]
        else:
            return ["read"]


class DatabaseRouter:
    """
    A router to control if database should use primary database or mongodb
    """

    log_models = {"accesslog"}

    def db_for_read(self, model, **_hints):
        if model._meta.model_name in self.log_models:
            return "log_db"
        return "default"

    def db_for_write(self, model, **_hints):
        if model._meta.model_name in self.log_models:
            return "log_db"
        return "default"

    def allow_migrate(self, _db, _app_label, model_name=None, **_hints):
        if _db == "log_db" or model_name in self.log_models:
            return False
        return True


class StandardResultsSetPagination(pagination.PageNumberPagination):
    # Client can control the page using this query parameter.
    page_query_param = "page"

    # Client can control the page size using this query parameter.
    # Default is 'None'. Set to eg 'page_size' to enable usage.
    page_size_query_param = "page_size"

    # Set to an integer to limit the maximum page size the client may request.
    # Only relevant if 'page_size_query_param' has also been set.
    max_page_size = 500

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "results": data,
            }
        )

    def get_page_size(self, request):
        if self.page_size_query_param in request.query_params:
            try:
                return pagination._positive_int(
                    request.query_params[self.page_size_query_param],
                    strict=True,
                    cutoff=self.max_page_size,
                )
            except (KeyError, ValueError):
                pass
        return self.page_size
