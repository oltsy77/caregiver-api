from rest_framework.pagination import LimitOffsetPagination


class VisitPagination(LimitOffsetPagination):
    default_limit = 20
    max_limit = 100
