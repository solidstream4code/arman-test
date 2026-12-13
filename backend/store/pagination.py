from rest_framework.pagination import PageNumberPagination


class DefaultPagination(PageNumberPagination):
    """Page size 50 by default, but clients can request more with ?page_size=,
    up to a sane cap. Enables 'load more' on the store and full admin lists."""

    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 1000
