from rest_framework.pagination import LimitOffsetPagination


class DetailPagination(LimitOffsetPagination):
    default_limit = 6
    max_limit = 25
